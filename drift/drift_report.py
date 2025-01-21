"""Generate Evidently drift report from payload samples"""

import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict
import pandas as pd

# Note: evidently>=0.4.14 required
try:
    from evidently.report import Report
    from evidently.metric_preset import DataDriftPreset, DataQualityPreset
    from evidently.metrics import DatasetDriftMetric, ColumnDriftMetric
except ImportError:
    logging.warning("Evidently not installed. Install with: pip install evidently>=0.4.14")
    Report = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_samples(samples_path: str) -> pd.DataFrame:
    """Load samples and convert to DataFrame"""
    with open(samples_path) as f:
        samples = json.load(f)
    
    df = pd.DataFrame(samples)
    logger.info(f"Loaded {len(df)} samples")
    return df


def generate_drift_report(
    current_df: pd.DataFrame,
    reference_df: pd.DataFrame,
    output_path: str,
) -> Dict:
    """
    Generate Evidently drift report.
    
    Args:
        current_df: Current period data
        reference_df: Reference period data
        output_path: Path to save HTML report
        
    Returns:
        Drift metrics summary
    """
    if Report is None:
        logger.error("Evidently not installed")
        return {"error": "evidently package not installed"}
    
    logger.info("Generating drift report...")
    
    # Create report
    report = Report(metrics=[
        DataDriftPreset(),
        DataQualityPreset(),
    ])
    
    # Run report
    report.run(
        reference_data=reference_df,
        current_data=current_df,
    )
    
    # Save HTML report
    report.save_html(output_path)
    logger.info(f"Report saved to {output_path}")
    
    # Extract summary metrics
    results = report.as_dict()
    
    # Parse drift results
    drift_detected = results.get("metrics", [{}])[0].get("result", {}).get("dataset_drift", False)
    drift_share = results.get("metrics", [{}])[0].get("result", {}).get("drift_share", 0.0)
    
    summary = {
        "timestamp": datetime.now().isoformat(),
        "drift_detected": drift_detected,
        "drift_share": drift_share,
        "reference_rows": len(reference_df),
        "current_rows": len(current_df),
    }
    
    logger.info(f"Drift detected: {drift_detected} (share: {drift_share:.2%})")
    
    return summary


def main():
    """Main execution"""
    import sys
    
    # Paths
    samples_path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/payload_samples.json"
    output_path = sys.argv[2] if len(sys.argv) > 2 else "/tmp/drift_report.html"
    
    # Load data
    all_samples = load_samples(samples_path)
    
    # Split into reference (first half) and current (second half)
    split_idx = len(all_samples) // 2
    reference_df = all_samples[:split_idx].copy()
    current_df = all_samples[split_idx:].copy()
    
    # Generate report
    summary = generate_drift_report(reference_df, current_df, output_path)
    
    # Save summary
    summary_path = output_path.replace(".html", "_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    
    logger.info(f"✅ Drift report complete: {output_path}")
    
    # Alert if drift detected
    if summary.get("drift_detected"):
        logger.warning("⚠️  DRIFT DETECTED! Review report and investigate.")
        return 1
    else:
        logger.info("✅ No significant drift detected")
        return 0


if __name__ == "__main__":
    exit(main())
