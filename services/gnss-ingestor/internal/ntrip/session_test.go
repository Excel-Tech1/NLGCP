package ntrip

import (
	"context"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func TestSessionRecordedFileCountsFrames(t *testing.T) {
	path := filepath.Join(t.TempDir(), "recorded.rtcm3")
	if err := os.WriteFile(path, testPayload(), 0o600); err != nil {
		t.Fatal(err)
	}
	cfg := DefaultConfig()
	cfg.RecordedFile = path
	cfg.MaxCaptureFrames = 0
	if problems := cfg.Validate(); len(problems) != 0 {
		t.Fatalf("recorded config should validate without host: %v", problems)
	}
	runner := NewSessionRunner(cfg, nil)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := runner.Run(ctx); err != nil {
		t.Fatalf("recorded run: %v", err)
	}
	snap := runner.Snapshot()
	if snap["state"] != "COMPLETED" {
		t.Fatalf("state = %v, want COMPLETED", snap["state"])
	}
	if snap["frames_received"] != int64(3) {
		t.Fatalf("frames = %v, want 3", snap["frames_received"])
	}
	if snap["frames_crc_ok"] != int64(3) {
		t.Fatalf("crc_ok = %v, want 3", snap["frames_crc_ok"])
	}
}

func TestSessionLiveFakeCaster(t *testing.T) {
	caster := startFakeCaster(t, "valid", testPayload())
	host, port := caster.addr()
	cfg := DefaultConfig()
	cfg.Host = host
	cfg.Port = port
	cfg.Mountpoint = "TEST00SYN"
	cfg.ReadTimeoutS = 2
	cfg.HandshakeTimeoutS = 5
	cfg.MaxReconnects = 0
	runner := NewSessionRunner(cfg, nil)
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	done := make(chan error, 1)
	go func() { done <- runner.Run(ctx) }()
	deadline := time.Now().Add(10 * time.Second)
	for time.Now().Before(deadline) {
		if runner.Snapshot()["frames_received"] == int64(3) {
			break
		}
		time.Sleep(100 * time.Millisecond)
	}
	cancel()
	select {
	case <-done:
	case <-time.After(5 * time.Second):
		t.Fatal("session did not stop after cancel")
	}
	if got := runner.Snapshot()["frames_received"]; got != int64(3) {
		t.Fatalf("live frames = %v, want 3", got)
	}
}

func TestSessionLiveAuthFailureIsTerminal(t *testing.T) {
	caster := startFakeCaster(t, "auth-fail", nil)
	host, port := caster.addr()
	cfg := DefaultConfig()
	cfg.Host = host
	cfg.Port = port
	cfg.Mountpoint = "TEST00SYN"
	cfg.HandshakeTimeoutS = 5
	cfg.MaxReconnects = 5
	runner := NewSessionRunner(cfg, nil)
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	if err := runner.Run(ctx); err == nil {
		t.Fatal("auth failure should return error")
	}
	if runner.Snapshot()["connect_attempts"] != int64(1) {
		t.Fatalf("terminal failure must not reconnect, attempts=%v", runner.Snapshot()["connect_attempts"])
	}
}
