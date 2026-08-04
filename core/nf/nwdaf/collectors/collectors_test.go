package collectors

import (
	"testing"

	"github.com/mmt/mmt-studio-core/nf/attribution"
	"github.com/mmt/mmt-studio-core/nf/nwdaf/analytics"
)

func TestCollectAMFDataUsesAttributionRecordsPerSUPI(t *testing.T) {
	attribution.Clear()
	t.Cleanup(attribution.Clear)
	attribution.RecordAuthFailure("901700000000001", "gNB-01", "cell-7")

	points := CollectAMFData()

	var found bool
	for _, p := range points {
		if p.AnalyticsID != analytics.AnalyticsUEMobility {
			continue
		}
		if p.IMSI != "901700000000001" {
			continue
		}
		if p.Origin != "gNB-01" || p.CellID != "cell-7" {
			t.Fatalf("expected origin/cell_id to be copied from attribution record, got origin=%q cell_id=%q", p.Origin, p.CellID)
		}
		found = true
		break
	}

	if !found {
		t.Fatalf("expected a UE mobility data point for SUPI 901700000000001, got %+v", points)
	}
}
