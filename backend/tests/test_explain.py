"""
Test script for the SHAP explainability endpoint
"""

import json
import requests
import time
import subprocess
import os
import signal

BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_explain_endpoint():
    """Test the /explain endpoint"""
    
    # Start the API server
    print("[*] Starting FastAPI server...")
    server_process = subprocess.Popen(
        ["c:/Tmp/Data Set/.venv/Scripts/python.exe", "main.py"],
        cwd="c:/Tmp/Data Set",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    # Wait for server to start
    time.sleep(5)
    
    try:
        # Test 1: Health check
        print("\n[TEST 1] Health check...")
        response = requests.get(f"{BASE_URL}/health", timeout=TIMEOUT)
        health_data = response.json()
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(health_data, indent=2)}")
        assert response.status_code == 200, "Health check failed"
        assert health_data.get("models_loaded") == True, "Models not loaded"
        print("[SUCCESS] Health check passed")
        
        # Test 2: Explain normal traffic
        print("\n[TEST 2] Explain normal traffic...")
        normal_request = {
            "duration": 100.5,
            "packet_count": 50,
            "byte_count": 5000,
            "src_port": 12345,
            "dst_port": 80,
            "protocol": 6
        }
        response = requests.post(
            f"{BASE_URL}/explain",
            json=normal_request,
            timeout=TIMEOUT
        )
        explain_data = response.json()
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(explain_data, indent=2)}")
        assert response.status_code == 200, f"Explain failed: {explain_data}"
        assert "prediction" in explain_data, "No prediction in response"
        assert "confidence" in explain_data, "No confidence in response"
        assert "top_features" in explain_data, "No top_features in response"
        assert "reason" in explain_data, "No reason in response"
        assert len(explain_data["top_features"]) > 0, "No features in response"
        print(f"[SUCCESS] Explained prediction: {explain_data['prediction']}")
        print(f"Confidence: {explain_data['confidence']:.2%}")
        print(f"Reason: {explain_data['reason']}")
        print(f"Top features: {[f['feature'] for f in explain_data['top_features']]}")
        
        # Test 3: Explain suspicious traffic (high byte count)
        print("\n[TEST 3] Explain suspicious traffic...")
        suspicious_request = {
            "duration": 5000.0,
            "packet_count": 5000,
            "byte_count": 500000,
            "src_port": 54321,
            "dst_port": 443,
            "protocol": 6
        }
        response = requests.post(
            f"{BASE_URL}/explain",
            json=suspicious_request,
            timeout=TIMEOUT
        )
        explain_data = response.json()
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(explain_data, indent=2)}")
        assert response.status_code == 200, f"Explain failed: {explain_data}"
        print(f"[SUCCESS] Explained suspicious prediction: {explain_data['prediction']}")
        print(f"Confidence: {explain_data['confidence']:.2%}")
        print(f"Reason: {explain_data['reason']}")
        
        # Test 4: Compare with /predict
        print("\n[TEST 4] Compare /explain with /predict...")
        test_request = {
            "duration": 100.0,
            "packet_count": 100,
            "byte_count": 10000,
            "src_port": 54321,
            "dst_port": 80,
            "protocol": 6
        }
        
        # Get prediction
        pred_response = requests.post(
            f"{BASE_URL}/predict",
            json=test_request,
            timeout=TIMEOUT
        )
        pred_data = pred_response.json()
        
        # Get explanation
        explain_response = requests.post(
            f"{BASE_URL}/explain",
            json=test_request,
            timeout=TIMEOUT
        )
        explain_data = explain_response.json()
        
        print(f"Prediction endpoint result: {pred_data['prediction']} ({pred_data['confidence']:.2%})")
        print(f"Explain endpoint result: {explain_data['prediction']} ({explain_data['confidence']:.2%})")
        
        # They should match
        assert pred_data['prediction'] == explain_data['prediction'], "Predictions don't match!"
        print("[SUCCESS] Predictions match between /predict and /explain")
        
        # Test 5: Feature importance ranking
        print("\n[TEST 5] Verify feature importance ranking...")
        top_features = explain_data["top_features"]
        print(f"Number of top features: {len(top_features)}")
        print(f"Features in order of importance:")
        for i, feature in enumerate(top_features, 1):
            print(f"  {i}. {feature['feature']:15} - Impact: {feature['impact']:.6f}")
        
        # Impact values should be in descending order
        for i in range(len(top_features) - 1):
            assert top_features[i]['impact'] >= top_features[i+1]['impact'], \
                "Features not sorted by impact!"
        print("[SUCCESS] Features are correctly sorted by impact")
        
        print("\n" + "="*60)
        print("[ALL TESTS PASSED]")
        print("="*60)
        
    except Exception as e:
        print(f"\n[ERROR] Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Stop the server
        print("\n[*] Stopping FastAPI server...")
        os.kill(server_process.pid, signal.SIGTERM)
        server_process.wait()

if __name__ == "__main__":
    test_explain_endpoint()
