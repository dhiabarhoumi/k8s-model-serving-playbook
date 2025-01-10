"""Contract tests for API schema"""

import pytest
from fastapi.testclient import TestClient
from gateway.app import app

client = TestClient(app)


class TestEmbedContract:
    """Test embed endpoint contract"""
    
    def test_embed_request_schema(self):
        """Verify request schema"""
        response = client.post(
            "/embed",
            json={
                "model": "bge-small",
                "input": ["test"]
            },
            headers={"X-Api-Key": "test"}
        )
        assert response.status_code == 200
    
    def test_embed_response_schema(self):
        """Verify response schema"""
        response = client.post(
            "/embed",
            json={
                "model": "bge-small",
                "input": ["test"]
            },
            headers={"X-Api-Key": "test"}
        )
        data = response.json()
        
        # Required fields
        assert "embeddings" in data
        assert "model" in data
        assert "usage" in data
        
        # Type checks
        assert isinstance(data["embeddings"], list)
        assert isinstance(data["model"], str)
        assert isinstance(data["usage"], dict)
        assert "tokens" in data["usage"]
    
    def test_embed_max_input_length(self):
        """Test max input validation"""
        long_text = "a" * 10000
        response = client.post(
            "/embed",
            json={
                "model": "bge-small",
                "input": [long_text]
            },
            headers={"X-Api-Key": "test"}
        )
        assert response.status_code == 422


class TestGenerateContract:
    """Test generate endpoint contract"""
    
    def test_generate_request_schema(self):
        """Verify request schema"""
        response = client.post(
            "/generate",
            json={
                "model": "phi-2",
                "prompt": "test",
                "max_tokens": 100
            },
            headers={"X-Api-Key": "test"}
        )
        assert response.status_code == 200
    
    def test_generate_response_schema(self):
        """Verify response schema"""
        response = client.post(
            "/generate",
            json={
                "model": "phi-2",
                "prompt": "test"
            },
            headers={"X-Api-Key": "test"}
        )
        data = response.json()
        
        # Required fields
        assert "generated_text" in data
        assert "model" in data
        assert "usage" in data
        assert "finish_reason" in data
        
        # Usage schema
        usage = data["usage"]
        assert "prompt_tokens" in usage
        assert "completion_tokens" in usage
        assert "total_tokens" in usage
        assert "cost_usd" in usage


class TestClassifyContract:
    """Test classify endpoint contract"""
    
    def test_classify_request_schema(self):
        """Verify request schema"""
        response = client.post(
            "/classify",
            json={
                "model": "test_model",
                "features": {"feature1": 1.0}
            },
            headers={"X-Api-Key": "test"}
        )
        assert response.status_code == 200
    
    def test_classify_response_schema(self):
        """Verify response schema"""
        response = client.post(
            "/classify",
            json={
                "model": "test_model",
                "features": {"feature1": 1.0}
            },
            headers={"X-Api-Key": "test"}
        )
        data = response.json()
        
        # Required fields
        assert "prediction" in data
        assert "model" in data
        assert "latency_ms" in data
