package attribution

import "testing"

func TestRecordAuthAttemptDoesNotIncrementFailureCount(t *testing.T) {
	Clear()
	t.Cleanup(Clear)

	RecordAuthAttempt("imsi-001010123", "gNB-1", "cell-1")

	rec := GetRecord("imsi-001010123")
	if rec == nil {
		t.Fatal("expected record, got nil")
	}
	if rec.AttemptCount != 1 {
		t.Fatalf("expected AttemptCount=1, got %d", rec.AttemptCount)
	}
	if rec.FailureCount != 0 {
		t.Fatalf("expected FailureCount=0, got %d", rec.FailureCount)
	}
	if rec.DistinctOrigins != 1 {
		t.Fatalf("expected DistinctOrigins=1, got %d", rec.DistinctOrigins)
	}
	if rec.Origin != "gNB-1" {
		t.Fatalf("expected Origin=gNB-1, got %q", rec.Origin)
	}
	if rec.CellID != "cell-1" {
		t.Fatalf("expected CellID=cell-1, got %q", rec.CellID)
	}
}

func TestRecordAuthFailureTracksUniqueOrigins(t *testing.T) {
	Clear()
	t.Cleanup(Clear)

	RecordAuthAttempt("imsi-001010123", "gNB-1", "cell-1")
	RecordAuthAttempt("imsi-001010123", "gNB-1", "cell-2")
	RecordAuthAttempt("imsi-001010123", "gNB-2", "cell-3")
	RecordAuthFailure("imsi-001010123", "gNB-2", "cell-3")

	rec := GetRecord("imsi-001010123")
	if rec == nil {
		t.Fatal("expected record, got nil")
	}
	if rec.AttemptCount != 4 {
		t.Fatalf("expected AttemptCount=4, got %d", rec.AttemptCount)
	}
	if rec.FailureCount != 1 {
		t.Fatalf("expected FailureCount=1, got %d", rec.FailureCount)
	}
	if rec.DistinctOrigins != 2 {
		t.Fatalf("expected DistinctOrigins=2, got %d", rec.DistinctOrigins)
	}
	if rec.Origin != "gNB-2" {
		t.Fatalf("expected Origin=gNB-2, got %q", rec.Origin)
	}
	if rec.CellID != "cell-3" {
		t.Fatalf("expected CellID=cell-3, got %q", rec.CellID)
	}
}
