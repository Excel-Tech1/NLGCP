// Command ingestor hosts the health boundary and, when a source is
// configured, runs the ingestion session (WS4): recorded .rtcm3 file via
// NLGCP_INGESTOR_RECORDED_FILE, or live NTRIP via NLGCP_NTRIP_* env. With no
// source configured it remains the honest health-only boundary (Phase 01).
package main

import (
	"context"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"sync"
	"syscall"
	"time"

	"github.com/nlgcp/nigeria-rtk-platform/services/gnss-ingestor/internal/config"
	"github.com/nlgcp/nigeria-rtk-platform/services/gnss-ingestor/internal/health"
	"github.com/nlgcp/nigeria-rtk-platform/services/gnss-ingestor/internal/ntrip"
)

const (
	defaultReadHeaderTimeout = 5 * time.Second
	defaultReadTimeout       = 10 * time.Second
	defaultWriteTimeout      = 10 * time.Second
	defaultIdleTimeout       = 60 * time.Second
	defaultShutdownTimeout   = 5 * time.Second
	defaultMaxHeaderBytes    = 8192
)

func buildHTTPServer(address string, handler http.Handler) *http.Server {
	return &http.Server{
		Addr:              address,
		Handler:           handler,
		ReadHeaderTimeout: defaultReadHeaderTimeout,
		ReadTimeout:       defaultReadTimeout,
		WriteTimeout:      defaultWriteTimeout,
		IdleTimeout:       defaultIdleTimeout,
		MaxHeaderBytes:    defaultMaxHeaderBytes,
	}
}

func main() {
	settings := config.Load()
	ntripConfig := ntrip.ConfigFromEnv()
	recorded := ntripConfig.RecordedFile != ""
	configured := recorded || ntripConfig.Host != "" || ntripConfig.Mountpoint != "" || ntripConfig.Username != ""
	problems := []string{}
	if configured {
		problems = ntripConfig.Validate()
	}
	reporter := health.NewReporter(configured, problems)
	stopContext, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	var sessionWg sync.WaitGroup
	if configured && len(problems) == 0 {
		session := ntrip.NewSessionRunner(ntripConfig, reporter.SetStreamState)
		reporter.SetMetricsProvider(session.Snapshot)
		sessionWg.Add(1)
		go func() {
			defer sessionWg.Done()
			mode := "live"
			if recorded {
				mode = "recorded"
			}
			slog.Info("starting ingestion session", "mode", mode)
			if err := session.Run(stopContext); err != nil {
				slog.Error("ingestion session ended with error", "error", err)
				reporter.SetStreamState("ERROR")
			} else {
				slog.Info("ingestion session ended", "state", session.Snapshot()["state"])
			}
		}()
	} else if configured {
		slog.Error("ingestion not started: invalid configuration", "problems", problems)
		reporter.SetStreamState("DISCONNECTED")
	}

	mux := http.NewServeMux()
	mux.HandleFunc("GET /health", health.Handler)
	mux.HandleFunc("GET /live", health.Handler)
	mux.HandleFunc("GET /ready", reporter.ReadyHandler)
	mux.HandleFunc("GET /status", reporter.StatusHandler)
	server := buildHTTPServer(settings.Address, mux)
	slog.Info("starting GNSS ingestor health boundary", "address", settings.Address, "configured_stream", configured)
	go func() {
		if err := server.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			slog.Error("server stopped", "error", err)
			os.Exit(1)
		}
	}()
	<-stopContext.Done()
	slog.Info("shutdown requested")
	shutdownCtx, cancel := context.WithTimeout(context.Background(), defaultShutdownTimeout)
	defer cancel()
	if err := server.Shutdown(shutdownCtx); err != nil {
		slog.Error("graceful shutdown failed", "error", err)
		os.Exit(1)
	}
	// stopContext already cancelled the session; give it a bounded grace.
	done := make(chan struct{})
	go func() {
		sessionWg.Wait()
		close(done)
	}()
	select {
	case <-done:
	case <-time.After(defaultShutdownTimeout):
		slog.Error("ingestion session did not stop within grace period")
		os.Exit(1)
	}
}
