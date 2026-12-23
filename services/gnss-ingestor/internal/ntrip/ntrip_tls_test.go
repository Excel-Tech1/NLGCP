package ntrip

// Sprint S2 (SEC-01): Go ingestor validated-TLS dial path tests.
// Certificates are generated in-test (ephemeral, 127.0.0.1 only); nothing
// here contacts a live caster or uses committed key material.

import (
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/pem"
	"math/big"
	"net"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func selfSignedCA(t *testing.T, dnsName string) (tls.Certificate, []byte) {
	t.Helper()
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		t.Fatal(err)
	}
	template := &x509.Certificate{
		SerialNumber: big.NewInt(1),
		Subject:      pkix.Name{CommonName: dnsName},
		NotBefore:    time.Now().Add(-time.Hour),
		NotAfter:     time.Now().Add(time.Hour),
		KeyUsage:     x509.KeyUsageDigitalSignature | x509.KeyUsageKeyEncipherment | x509.KeyUsageCertSign,
		ExtKeyUsage:  []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth},
		DNSNames:     []string{dnsName},
		IPAddresses:  []net.IP{net.ParseIP("127.0.0.1")},
		IsCA:         true,
	}
	der, err := x509.CreateCertificate(rand.Reader, template, template, &key.PublicKey, key)
	if err != nil {
		t.Fatal(err)
	}
	keyDER, err := x509.MarshalECPrivateKey(key)
	if err != nil {
		t.Fatal(err)
	}
	pair, err := tls.X509KeyPair(
		pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: der}),
		pem.EncodeToMemory(&pem.Block{Type: "EC PRIVATE KEY", Bytes: keyDER}),
	)
	if err != nil {
		t.Fatal(err)
	}
	caPEM := pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: der})
	return pair, caPEM
}

func startTLSFakeCaster(t *testing.T, payload []byte) *fakeCaster {
	t.Helper()
	cert, _ := selfSignedCACert(t)
	base, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	listener := tls.NewListener(base, &tls.Config{
		Certificates: []tls.Certificate{cert},
		MinVersion:   tls.VersionTLS12,
	})
	caster := &fakeCaster{listener: listener, scenario: "valid", payload: payload}
	go func() {
		for {
			conn, err := listener.Accept()
			if err != nil {
				return
			}
			go caster.handle(conn)
		}
	}()
	t.Cleanup(func() { _ = listener.Close() })
	return caster
}

// selfSignedCACert returns the server certificate used by the TLS fake
// caster; the matching CA PEM is written by caFileFor.
var tlsTestCert tls.Certificate
var tlsTestCAPEM []byte

func selfSignedCACert(t *testing.T) (tls.Certificate, []byte) {
	t.Helper()
	if tlsTestCAPEM == nil {
		tlsTestCert, tlsTestCAPEM = selfSignedCA(t, "localhost")
	}
	return tlsTestCert, tlsTestCAPEM
}

func caFileFor(t *testing.T, pemBytes []byte) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "ca.pem")
	if err := os.WriteFile(path, pemBytes, 0o600); err != nil {
		t.Fatal(err)
	}
	return path
}

func TestClientValidatedTLSWithCAStreamsFrames(t *testing.T) {
	caster := startTLSFakeCaster(t, testPayload())
	_, caPEM := selfSignedCACert(t)
	host, port := caster.addr()
	client := testClientFor(host, port)
	client.cfg.UseTLS = true
	client.cfg.TLSCACertFile = caFileFor(t, caPEM)
	client.cfg.TLSServerName = "localhost"
	if problems := client.cfg.Validate(); len(problems) != 0 {
		t.Fatalf("config problems: %v", problems)
	}
	conn, err := client.Dial()
	if err != nil {
		t.Fatalf("validated TLS dial: %v", err)
	}
	defer func() { _ = conn.Close() }()
	if _, err := conn.Write(BuildStreamRequest(client.cfg)); err != nil {
		t.Fatal(err)
	}
	status, _, prefix := readHeadAndPrefix(t, conn, client.cfg.MaxHeaderBytes)
	if result := ValidateStreamResponse(status, nil, prefix); !result.OK {
		t.Fatalf("handshake = %+v", result)
	}
	framer, _ := NewFramer(MaxRTCMLen)
	frames := len(framer.Feed(prefix))
	chunk := make([]byte, 4096)
	_ = conn.SetDeadline(time.Now().Add(5 * time.Second))
	for {
		n, err := conn.Read(chunk)
		if n > 0 {
			frames += len(framer.Feed(chunk[:n]))
		}
		if err != nil {
			break
		}
	}
	if frames != 3 {
		t.Fatalf("frames = %d, want 3 CRC-framed payload messages", frames)
	}
}

func TestClientValidatedTLSRejectsWrongCA(t *testing.T) {
	caster := startTLSFakeCaster(t, testPayload())
	_, otherCAPEM := selfSignedCA(t, "wrong-ca.example")
	host, port := caster.addr()
	client := testClientFor(host, port)
	client.cfg.UseTLS = true
	client.cfg.TLSCACertFile = caFileFor(t, otherCAPEM)
	client.cfg.TLSServerName = "localhost"
	conn, err := client.Dial()
	if err == nil {
		_ = conn.Close()
		t.Fatal("dial with wrong CA succeeded; want certificate verification failure")
	}
}

func TestConfigTLSOptionsRequireUseTLS(t *testing.T) {
	cfg := DefaultConfig()
	cfg.Host = "127.0.0.1"
	cfg.Mountpoint = "TEST00SYN"
	cfg.TLSCACertFile = "/tmp/ca.pem"
	problems := cfg.Validate()
	found := false
	for _, p := range problems {
		if p == "tls_ca_file/tls_server_name require use_tls" {
			found = true
		}
	}
	if !found {
		t.Fatalf("problems = %v, want tls_ca_file require-use_tls problem", problems)
	}
}
