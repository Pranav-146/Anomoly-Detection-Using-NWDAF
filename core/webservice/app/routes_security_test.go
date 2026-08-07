package app

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"testing"

	"github.com/go-chi/chi/v5"
	"github.com/mmt/mmt-studio-core/db/engine"
	"github.com/mmt/mmt-studio-core/infra/roaming"
)

func setupSecurityTest(t *testing.T) *Server {
	engine.Close()
	engine.DBFilePath = filepath.Join(t.TempDir(), "security.db")
	if err := engine.EnsureSchema(); err != nil {
		t.Fatalf("ensure schema: %v", err)
	}

	s := &Server{Router: chi.NewRouter(), routes: make(map[string]string)}
	s.registerSecurityRoutes()
	return s
}

func TestSecurityEnforcementDisabledByDefault(t *testing.T) {
	t.Setenv("SECURITY_ENFORCEMENT_MODE", "")

	s := setupSecurityTest(t)
	body := bytes.NewBufferString(`{"action":"STEP_UP_AUTH","imsi":"imsi-42"}`)
	req := httptest.NewRequest(http.MethodPost, "/api/security/enforce", body)
	res := httptest.NewRecorder()

	s.Router.ServeHTTP(res, req)
	if res.Code != http.StatusAccepted {
		t.Fatalf("expected 202 when enforcement is disabled, got %d body=%s", res.Code, res.Body.String())
	}
	var payload map[string]any
	if err := json.Unmarshal(res.Body.Bytes(), &payload); err != nil {
		t.Fatalf("decode payload: %v", err)
	}
	if payload["enforced"] != false {
		t.Fatalf("expected enforced=false when disabled, got %#v", payload["enforced"])
	}
}

func TestSecurityEnforcementExecutesSessionReleaseWhenEnabled(t *testing.T) {
	t.Setenv("SECURITY_ENFORCEMENT_MODE", "true")

	s := setupSecurityTest(t)
	if err := roaming.CreateSession("imsi-9001", "home-plmn", "visited-plmn", "inbound", "hr", nil); err != nil {
		t.Fatalf("create session: %v", err)
	}

	body := bytes.NewBufferString(`{"action":"SESSION_RELEASE","imsi":"imsi-9001"}`)
	req := httptest.NewRequest(http.MethodPost, "/api/security/enforce", body)
	res := httptest.NewRecorder()

	s.Router.ServeHTTP(res, req)
	if res.Code != http.StatusOK {
		t.Fatalf("expected 200 when enabled, got %d body=%s", res.Code, res.Body.String())
	}
	var payload map[string]any
	if err := json.Unmarshal(res.Body.Bytes(), &payload); err != nil {
		t.Fatalf("decode payload: %v", err)
	}
	if payload["enforced"] != true {
		t.Fatalf("expected enforced=true when enabled, got %#v", payload["enforced"])
	}
	if payload["action"] != "SESSION_RELEASE" {
		t.Fatalf("expected action SESSION_RELEASE, got %#v", payload["action"])
	}
}
