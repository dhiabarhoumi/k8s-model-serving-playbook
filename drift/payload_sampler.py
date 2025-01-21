"""Evidently drift detection for model inputs"""

import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
import random

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def sample_recent_requests(hours: int = 1, sample_size: int = 1000) -> List[Dict[str, Any]]:
    """
    Sample recent requests from gateway logs or metrics endpoint.
    
    In production, this would query Loki or a sampling endpoint.
    For now, we generate synthetic samples.
    
    Args:
        hours: Hours of history to sample
        sample_size: Number of samples to collect
        
    Returns:
        List of request payloads
    """
    logger.info(f"Sampling requests from last {hours} hour(s)")
    
    # Simulate sampling from logs
    samples = []
    
    for i in range(sample_size):
        # Generate synthetic request data
        request_type = random.choice(["embed", "generate", "classify"])
        
        if request_type == "embed":
            text_length = int(random.gauss(150, 50))
            text_length = max(10, min(500, text_length))
            
            samples.append({
                "endpoint": "embed",
                "model": random.choice(["bge-small", "bge-base"]),
                "input_length": text_length,
                "language": random.choices(
                    ["en", "fr", "de", "es", "other"],
                    weights=[0.7, 0.1, 0.1, 0.05, 0.05]
                )[0],
                "timestamp": (
                    datetime.now() - timedelta(seconds=random.randint(0, hours*3600))
                ).isoformat(),
            })
        
        elif request_type == "generate":
            prompt_length = int(random.gauss(50, 20))
            prompt_length = max(5, min(200, prompt_length))
            
            samples.append({
                "endpoint": "generate",
                "model": random.choice(["phi-2", "mistral-7b"]),
                "prompt_length": prompt_length,
                "max_tokens": random.choice([50, 100, 128, 256]),
                "temperature": round(random.uniform(0.1, 1.5), 2),
                "timestamp": (
                    datetime.now() - timedelta(seconds=random.randint(0, hours*3600))
                ).isoformat(),
            })
        
        else:  # classify
            samples.append({
                "endpoint": "classify",
                "model": "xgboost_fraud_v1",
                "feature_count": random.choice([5, 10, 15]),
                "timestamp": (
                    datetime.now() - timedelta(seconds=random.randint(0, hours*3600))
                ).isoformat(),
            })
    
    logger.info(f"Collected {len(samples)} samples")
    return samples


def save_samples(samples: List[Dict[str, Any]], output_path: str):
    """Save samples to file"""
    with open(output_path, "w") as f:
        json.dump(samples, f, indent=2)
    logger.info(f"Saved samples to {output_path}")


if __name__ == "__main__":
    import sys
    
    output_path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/payload_samples.json"
    
    samples = sample_recent_requests(hours=1, sample_size=1000)
    save_samples(samples, output_path)
    
    logger.info("✅ Sampling complete")
