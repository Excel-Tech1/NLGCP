package ntrip

import (
	"os"
	"strconv"
	"strings"
)

// Environment variable convention for secure NTRIP configuration.
// Secrets travel via environment only and are never required for tests.
const (
	EnvHost      = "NLGCP_NTRIP_HOST"
	EnvPort      = "NLGCP_NTRIP_PORT"
	EnvMount     = "NLGCP_NTRIP_MOUNTPOINT"
	EnvUser      = "NLGCP_NTRIP_USERNAME"
	EnvPassword  = "NLGCP_NTRIP_PASSWORD"
	EnvTLS       = "NLGCP_NTRIP_TLS"
	EnvTLSCAFile = "NLGCP_NTRIP_TLS_CA_FILE"
	EnvTLSServer = "NLGCP_NTRIP_TLS_SERVER_NAME"
	EnvUserAgent = "NLGCP_NTRIP_USER_AGENT"
	EnvGGA       = "NLGCP_NTRIP_GGA"
	// WS4 recorded-stream mode: stream a local .rtcm3 file through the same
	// framer/metrics path as live TCP (no host/mountpoint required).
	EnvRecordedFile    = "NLGCP_INGESTOR_RECORDED_FILE"
	EnvPlaybackDelayMs = "NLGCP_INGESTOR_PLAYBACK_DELAY_MS"
	EnvMaxFrames       = "NLGCP_NTRIP_MAX_CAPTURE_FRAMES"
	EnvMinFree         = "NLGCP_NTRIP_MIN_FREE_DISK_BYTES"
	EnvRotations       = "NLGCP_NTRIP_MAX_CAPTURE_ROTATIONS"

	DefaultPort      = 2101
	DefaultUserAgent = "NLGCP-Phase10/1.0"
)

// Config is the secure NTRIP client configuration.
type Config struct {
	Host                string
	Port                int
	Mountpoint          string
	Username            string
	Password            string
	UseTLS              bool
	UserAgent           string
	GGASentence         string
	DialTimeoutS        float64
	TLSHandshakeTimeout float64
	HandshakeTimeoutS   float64
	ReadTimeoutS        float64
	IdleTimeoutS        float64
	MaxReconnects       int
	ReconnectBaseDelayS float64
	ReconnectMaxDelayS  float64
	BufferCapacity      int
	MaxFrameLength      int
	MaxHeaderBytes      int
	MaxSourcetableBytes int
	MaxCaptureBytes     int64
	MaxCaptureSeconds   float64
	MaxCaptureFrames    int
	MinFreeDiskBytes    int64
	MaxCaptureRotations int
	LogLevel            string
	MetricsEnabled      bool
	NATSURL             string
	NATSSubjectPrefix   string
	RecordedFile        string
	PlaybackDelayMs     int
	AllowInsecureTLS    bool
	// Validated-TLS options (sprint S2): PEM CA bundle file added to the
	// system pool, and optional certificate ServerName override (needed
	// when dialing a lab caster by IP with an IP/DNS-SAN certificate).
	TLSCACertFile string
	TLSServerName string
}

// DefaultConfig returns bounded production defaults (no secrets).
func DefaultConfig() Config {
	return Config{
		Port:                DefaultPort,
		UserAgent:           DefaultUserAgent,
		DialTimeoutS:        5,
		TLSHandshakeTimeout: 5,
		HandshakeTimeoutS:   10,
		ReadTimeoutS:        10,
		IdleTimeoutS:        30,
		MaxReconnects:       8,
		ReconnectBaseDelayS: 1,
		ReconnectMaxDelayS:  30,
		BufferCapacity:      64,
		MaxFrameLength:      MaxRTCMLen,
		MaxHeaderBytes:      8192,
		MaxSourcetableBytes: 65536,
		MaxCaptureBytes:     64 << 20,
		MaxCaptureSeconds:   60,
		LogLevel:            "INFO",
		MetricsEnabled:      true,
		NATSSubjectPrefix:   "correction.live",
	}
}

// ConfigFromEnv builds configuration from the process environment.
// Missing optional values fall back to defaults; secrets are never invented.
func ConfigFromEnv() Config {
	cfg := DefaultConfig()
	cfg.Host = strings.TrimSpace(os.Getenv(EnvHost))
	if port, err := strconv.Atoi(strings.TrimSpace(os.Getenv(EnvPort))); err == nil && port != 0 {
		cfg.Port = port
	}
	cfg.Mountpoint = strings.TrimSpace(os.Getenv(EnvMount))
	cfg.Username = os.Getenv(EnvUser)
	cfg.Password = os.Getenv(EnvPassword)
	cfg.UseTLS = parseBool(os.Getenv(EnvTLS))
	cfg.AllowInsecureTLS = parseBool(os.Getenv("NLGCP_NTRIP_INSECURE_TLS"))
	cfg.TLSCACertFile = strings.TrimSpace(os.Getenv(EnvTLSCAFile))
	cfg.TLSServerName = strings.TrimSpace(os.Getenv(EnvTLSServer))
	if agent := os.Getenv(EnvUserAgent); agent != "" {
		cfg.UserAgent = agent
	}
	cfg.GGASentence = os.Getenv(EnvGGA)
	cfg.MaxCaptureFrames = parseInt(os.Getenv(EnvMaxFrames), 0)
	cfg.MinFreeDiskBytes = parseInt64(os.Getenv(EnvMinFree), 0)
	cfg.MaxCaptureRotations = parseInt(os.Getenv(EnvRotations), 0)
	if level := strings.TrimSpace(os.Getenv("NLGCP_INGESTOR_LOG_LEVEL")); level != "" {
		cfg.LogLevel = strings.ToUpper(level)
	}
	if raw := strings.TrimSpace(os.Getenv("NLGCP_INGESTOR_METRICS")); raw != "" {
		cfg.MetricsEnabled = parseBool(raw)
	}
	cfg.NATSURL = strings.TrimSpace(os.Getenv("NLGCP_NATS_URL"))
	if prefix := strings.TrimSpace(os.Getenv("NLGCP_NATS_SUBJECT_PREFIX")); prefix != "" {
		cfg.NATSSubjectPrefix = prefix
	}
	cfg.RecordedFile = strings.TrimSpace(os.Getenv(EnvRecordedFile))
	if delay := parseInt(rawEnv(EnvPlaybackDelayMs), 0); delay > 0 {
		cfg.PlaybackDelayMs = delay
	}
	return cfg
}

func rawEnv(name string) string { return strings.TrimSpace(os.Getenv(name)) }

func parseInt(raw string, fallback int) int {
	value, err := strconv.Atoi(strings.TrimSpace(raw))
	if err != nil {
		return fallback
	}
	return value
}

func parseInt64(raw string, fallback int64) int64 {
	value, err := strconv.ParseInt(strings.TrimSpace(raw), 10, 64)
	if err != nil {
		return fallback
	}
	return value
}

func parseBool(raw string) bool {
	switch strings.ToLower(strings.TrimSpace(raw)) {
	case "1", "true", "yes", "on":
		return true
	default:
		return false
	}
}

// Validate reports fail-closed configuration problems (empty = valid).
func (c Config) Validate() []string {
	var problems []string
	if c.RecordedFile != "" {
		// Recorded-stream mode (WS4): no caster host/mountpoint required;
		// remaining timeout/capture checks still apply below. Host checks
		// are skipped by branching around them.
		return c.validateCommon()
	}
	if c.Host == "" {
		problems = append(problems, "host must be non-empty")
	} else if strings.ContainsAny(c.Host, "/@ \t\r\n") || strings.Contains(c.Host, "://") {
		problems = append(problems, "host must be a hostname, not a URL or credential-bearing value")
	}
	if c.Port < 1 || c.Port > 65535 {
		problems = append(problems, "port out of range")
	}
	if c.Mountpoint == "" || c.Mountpoint == "/" {
		problems = append(problems, "mountpoint must be non-empty")
	} else if strings.ContainsAny(c.Mountpoint, "?#@ \t\r\n") {
		problems = append(problems, "mountpoint contains unsafe characters")
	}
	problems = append(problems, c.validateCommon()...)
	return problems
}

// validateCommon checks timeout/capture/policy invariants shared by live
// and recorded-stream modes.
func (c Config) validateCommon() []string {
	var problems []string
	for name, value := range map[string]float64{
		"dial_timeout_s": c.DialTimeoutS, "tls_timeout_s": c.TLSHandshakeTimeout,
		"handshake_timeout_s": c.HandshakeTimeoutS, "read_timeout_s": c.ReadTimeoutS,
		"idle_timeout_s": c.IdleTimeoutS,
	} {
		if value <= 0 {
			problems = append(problems, name+" must be > 0")
		}
	}
	if c.MaxReconnects < 0 {
		problems = append(problems, "max_reconnects must be >= 0")
	}
	if c.ReconnectBaseDelayS <= 0 || c.ReconnectMaxDelayS <= 0 {
		problems = append(problems, "reconnect delays must be > 0")
	}
	if c.BufferCapacity < 1 {
		problems = append(problems, "buffer_capacity must be >= 1")
	}
	if c.MaxFrameLength < 1 || c.MaxFrameLength > MaxRTCMLen {
		problems = append(problems, "max_frame_length must be within 1..1023")
	}
	if c.MaxCaptureBytes < 1 {
		problems = append(problems, "max_capture_bytes must be >= 1")
	}
	if c.MaxCaptureSeconds <= 0 {
		problems = append(problems, "max_capture_seconds must be > 0")
	}
	if c.MaxCaptureFrames < 0 || c.MinFreeDiskBytes < 0 || c.MaxCaptureRotations < 0 {
		problems = append(problems, "capture frame/disk/rotation limits must be >= 0")
	}
	switch c.LogLevel {
	case "DEBUG", "INFO", "WARNING", "ERROR":
	default:
		problems = append(problems, "log_level must be DEBUG, INFO, WARNING, or ERROR")
	}
	if c.NATSURL != "" && !strings.HasPrefix(c.NATSURL, "nats://") && !strings.HasPrefix(c.NATSURL, "tls://") {
		problems = append(problems, "nats_url must use nats:// or tls://")
	}
	if c.NATSSubjectPrefix == "" {
		problems = append(problems, "nats_subject_prefix must be non-empty")
	}
	if !c.UseTLS && (c.TLSCACertFile != "" || c.TLSServerName != "") {
		problems = append(problems, "tls_ca_file/tls_server_name require use_tls")
	}
	if c.TLSServerName != "" && (strings.ContainsAny(c.TLSServerName, "/@ \t\r\n") || strings.Contains(c.TLSServerName, "://")) {
		problems = append(problems, "tls_server_name must be a hostname, not a URL")
	}
	return problems
}

// RedactedSnapshot returns a log-safe configuration copy (no password).
func (c Config) RedactedSnapshot() map[string]string {
	password := ""
	if c.Password != "" {
		password = Redacted
	}
	tls := "false"
	if c.UseTLS {
		tls = "true"
	}
	return map[string]string{
		"host": c.Host, "port": strconv.Itoa(c.Port), "mountpoint": c.Mountpoint,
		"username": map[bool]string{true: Redacted, false: ""}[c.Username != ""],
		"password": password, "tls": tls, "user_agent": c.UserAgent,
	}
}
