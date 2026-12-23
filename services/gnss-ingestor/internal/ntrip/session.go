package ntrip

import (
	"context"
	"fmt"
	"io"
	"net"
	"os"
	"sync"
	"time"
)

// SessionRunner runs one ingestion source (recorded file or live NTRIP
// caster) through the shared Framer/metrics path. This is the WS4 wiring
// that connects the previously library-only client to the binary lifecycle:
// main() starts Run() when a source is configured, and Run() honours
// context cancellation for graceful shutdown. No source configured means
// main never constructs a session (health boundary only, reported honestly).
type SessionRunner struct {
	cfg     Config
	client  *Client
	onState func(string)

	mu       sync.Mutex
	state    string
	mode     string
	frames   int64
	crcOK    int64
	crcBad   int64
	bytes    int64
	byMsg    map[int]int64
	attempts int64
	lastErr  string
	started  time.Time
	lastSeen time.Time
}

func NewSessionRunner(cfg Config, onState func(string)) *SessionRunner {
	return &SessionRunner{
		cfg:     cfg,
		client:  NewClient(cfg, "ingestor", nil, "env-config"),
		onState: onState,
		state:   "IDLE",
		byMsg:   map[int]int64{},
	}
}

func (s *SessionRunner) setState(state, errText string) {
	s.mu.Lock()
	s.state = state
	if errText != "" {
		s.lastErr = errText
	}
	onState := s.onState
	s.mu.Unlock()
	if onState != nil {
		onState(state)
	}
}

// Snapshot returns a JSON-safe metrics view (never contains credentials).
func (s *SessionRunner) Snapshot() map[string]any {
	s.mu.Lock()
	defer s.mu.Unlock()
	msgs := map[string]int64{}
	for k, v := range s.byMsg {
		msgs[fmt.Sprintf("%d", k)] = v
	}
	out := map[string]any{
		"mode":             s.mode,
		"state":            s.state,
		"frames_received":  s.frames,
		"frames_crc_ok":    s.crcOK,
		"frames_crc_bad":   s.crcBad,
		"bytes_received":   s.bytes,
		"message_types":    msgs,
		"connect_attempts": s.attempts,
	}
	if !s.started.IsZero() {
		out["started_utc"] = s.started.UTC().Format(time.RFC3339)
	}
	if !s.lastSeen.IsZero() {
		out["last_frame_utc"] = s.lastSeen.UTC().Format(time.RFC3339)
	}
	if s.lastErr != "" {
		out["last_error"] = s.lastErr
	}
	return out
}

func (s *SessionRunner) record(frames []Frame, nBytes int) {
	if len(frames) == 0 && nBytes == 0 {
		return
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	s.bytes += int64(nBytes)
	s.lastSeen = time.Now()
	for _, f := range frames {
		s.frames++
		if f.CRCOK {
			s.crcOK++
		} else {
			s.crcBad++
		}
		if f.MessageNumber != nil {
			s.byMsg[*f.MessageNumber]++
		}
	}
}

// Run ingests until ctx is cancelled, the recorded file is exhausted, the
// caster closes the stream (live: reconnects bounded by MaxReconnects), or
// a terminal handshake failure occurs.
func (s *SessionRunner) Run(ctx context.Context) error {
	s.mu.Lock()
	s.started = time.Now()
	if s.cfg.RecordedFile != "" {
		s.mode = "RECORDED_FILE"
	} else {
		s.mode = "LIVE_NTRIP"
	}
	s.mu.Unlock()
	if s.cfg.RecordedFile != "" {
		return s.runRecorded(ctx)
	}
	return s.runLive(ctx)
}

func (s *SessionRunner) runRecorded(ctx context.Context) error {
	s.setState("STREAMING", "")
	file, err := os.Open(s.cfg.RecordedFile)
	if err != nil {
		s.setState("ERROR", "recorded file open failed")
		return fmt.Errorf("recorded file open failed: %w", err)
	}
	defer func() { _ = file.Close() }()
	framer, err := NewFramer(s.cfg.MaxFrameLength)
	if err != nil {
		s.setState("ERROR", "framer init failed")
		return err
	}
	buf := make([]byte, 8192)
	for {
		select {
		case <-ctx.Done():
			s.setState("STOPPED", "")
			return nil
		default:
		}
		n, readErr := file.Read(buf)
		if n > 0 {
			s.record(framer.Feed(buf[:n]), n)
			if s.cfg.PlaybackDelayMs > 0 {
				select {
				case <-ctx.Done():
					s.setState("STOPPED", "")
					return nil
				case <-time.After(time.Duration(s.cfg.PlaybackDelayMs) * time.Millisecond):
				}
			}
		}
		if readErr == io.EOF {
			s.setState("COMPLETED", "")
			return nil
		}
		if readErr != nil {
			s.setState("ERROR", "recorded read failed")
			return readErr
		}
	}
}

func (s *SessionRunner) runLive(ctx context.Context) error {
	policy := DefaultReconnectPolicy()
	var seed int64 = 1
	for attempt := 0; ; attempt++ {
		select {
		case <-ctx.Done():
			s.setState("STOPPED", "")
			return nil
		default:
		}
		s.mu.Lock()
		s.attempts++
		s.mu.Unlock()
		s.setState("CONNECTING", "")
		terminal, err := s.streamOnce(ctx)
		if ctx.Err() != nil {
			s.setState("STOPPED", "")
			return nil
		}
		if terminal {
			s.setState("ERROR", "terminal handshake failure")
			return err
		}
		if policy.Exhausted(attempt+1) || attempt >= s.cfg.MaxReconnects {
			s.setState("ERROR", "reconnect budget exhausted")
			if err != nil {
				return err
			}
			return fmt.Errorf("connection lost; reconnect budget exhausted")
		}
		delay := time.Duration(policy.DelayForAttempt(attempt, &seed) * float64(time.Second))
		s.setState("RECONNECTING", "")
		select {
		case <-ctx.Done():
			s.setState("STOPPED", "")
			return nil
		case <-time.After(delay):
		}
	}
}

// streamOnce performs one connect+handshake+read cycle. It returns
// terminal=true for failures that must never reconnect (auth/not-found).
func (s *SessionRunner) streamOnce(ctx context.Context) (bool, error) {
	conn, err := s.client.Dial()
	if err != nil {
		return false, err
	}
	defer func() { _ = conn.Close() }()
	go func() { // unblock reads on shutdown
		<-ctx.Done()
		_ = conn.Close()
	}()
	if _, err := conn.Write(BuildStreamRequest(s.cfg)); err != nil {
		return false, err
	}
	_ = conn.SetDeadline(time.Now().Add(seconds(s.cfg.HandshakeTimeoutS)))
	data := make([]byte, 0, 8192)
	chunk := make([]byte, 1024)
	var rest []byte
	for {
		head, remainder, ok := SplitHead(data, s.cfg.MaxHeaderBytes)
		if ok {
			status, _ := ParseHead(head)
			result := ValidateStreamResponse(status, nil, remainder)
			if !result.OK {
				return IsTerminal(result.Failure), fmt.Errorf("handshake refused: %s", result.Reason)
			}
			rest = remainder
			break
		}
		n, readErr := conn.Read(chunk)
		if n > 0 {
			data = append(data, chunk[:n]...)
		}
		if readErr != nil {
			return false, fmt.Errorf("handshake read failed: %w", readErr)
		}
	}
	s.setState("STREAMING", "")
	framer, err := NewFramer(s.cfg.MaxFrameLength)
	if err != nil {
		return true, err
	}
	idle := NewIdleTracker(seconds(s.cfg.IdleTimeoutS), time.Now)
	if len(rest) > 0 {
		s.record(framer.Feed(rest), len(rest))
		idle.NoteBytes()
	}
	buf := make([]byte, 4096)
	for {
		_ = conn.SetReadDeadline(time.Now().Add(seconds(s.cfg.ReadTimeoutS)))
		n, readErr := conn.Read(buf)
		if n > 0 {
			idle.NoteBytes()
			s.record(framer.Feed(buf[:n]), n)
		}
		if readErr != nil {
			if netErr, ok := readErr.(net.Error); ok && netErr.Timeout() && idle.Stalled() {
				return false, fmt.Errorf("stream stalled")
			}
			if ctx.Err() != nil {
				return false, nil
			}
			return false, fmt.Errorf("stream read failed: %w", readErr)
		}
		if idle.Stalled() {
			return false, fmt.Errorf("stream stalled")
		}
	}
}
