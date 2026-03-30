"""
Test Suite for Network Intrusion Detection System API
======================================================

Demonstrates how to interact with the FastAPI backend endpoints.
Tests authentication, prediction, anomaly detection, and risk assessment.

Run this script with: python test_api.py
"""

import sys
import time
import json
from typing import Dict, Any

try:
    import requests
except ImportError:
    print("ERROR: requests library not installed")
    print("Install with: pip install requests")
    sys.exit(1)


# Configuration
API_URL = "http://localhost:8000"
TIMEOUT = 10


class APITester:
    """Test harness for Network Intrusion Detection API."""
    
    def __init__(self, base_url: str = API_URL):
        """Initialize API tester."""
        self.base_url = base_url
        self.session = requests.Session()
    
    def print_divider(self, title: str = "") -> None:
        """Print formatted divider."""
        print("\n" + "=" * 70)
        if title:
            print(f"  {title}")
            print("=" * 70)
    
    def print_response(self, response: requests.Response) -> None:
        """Pretty print API response."""
        try:
            print(f"Status Code: {response.status_code}")
            data = response.json()
            print(json.dumps(data, indent=2))
        except Exception as e:
            print(f"Error: {e}")
            print(f"Response: {response.text[:200]}")
    
    def test_health(self) -> bool:
        """Test health check endpoint."""
        self.print_divider("HEALTH CHECK")
        
        try:
            response = self.session.get(
                f"{self.base_url}/health",
                timeout=TIMEOUT
            )
            self.print_response(response)
            return response.status_code == 200
        except requests.exceptions.ConnectionError:
            print("ERROR: Could not connect to API server")
            print(f"Make sure the server is running at {self.base_url}")
            return False
        except Exception as e:
            print(f"ERROR: {e}")
            return False
    
    def test_info(self) -> bool:
        """Test info endpoint."""
        self.print_divider("API INFORMATION")
        
        try:
            response = self.session.get(
                f"{self.base_url}/info",
                timeout=TIMEOUT
            )
            self.print_response(response)
            return response.status_code == 200
        except Exception as e:
            print(f"ERROR: {e}")
            return False
    
    def test_predict_normal(self) -> bool:
        """Test prediction endpoint with normal traffic."""
        self.print_divider("PREDICTION TEST - NORMAL TRAFFIC")
        
        payload = {
            "duration": 1000,
            "packet_count": 10,
            "byte_count": 5000,
            "src_port": 12345,
            "dst_port": 80,
            "protocol": 6
        }
        
        print("Payload:")
        print(json.dumps(payload, indent=2))
        print("\nResponse:")
        
        try:
            response = self.session.post(
                f"{self.base_url}/predict",
                json=payload,
                timeout=TIMEOUT
            )
            self.print_response(response)
            return response.status_code == 200
        except Exception as e:
            print(f"ERROR: {e}")
            return False
    
    def test_predict_attack(self) -> bool:
        """Test prediction endpoint with potential attack traffic."""
        self.print_divider("PREDICTION TEST - SUSPICIOUS TRAFFIC")
        
        # Unusual traffic pattern: many packets, high byte count, unusual port
        payload = {
            "duration": 100000,
            "packet_count": 5000,
            "byte_count": 50000000,
            "src_port": 54321,
            "dst_port": 22,
            "protocol": 6
        }
        
        print("Payload (suspicious traffic pattern):")
        print(json.dumps(payload, indent=2))
        print("\nResponse:")
        
        try:
            response = self.session.post(
                f"{self.base_url}/predict",
                json=payload,
                timeout=TIMEOUT
            )
            self.print_response(response)
            return response.status_code == 200
        except Exception as e:
            print(f"ERROR: {e}")
            return False
    
    def test_anomaly_detection(self) -> bool:
        """Test anomaly detection endpoint."""
        self.print_divider("ANOMALY DETECTION TEST")
        
        payload = {
            "duration": 50000,
            "packet_count": 1000,
            "byte_count": 2000000,
            "src_port": 9999,
            "dst_port": 443,
            "protocol": 6
        }
        
        print("Payload:")
        print(json.dumps(payload, indent=2))
        print("\nResponse:")
        
        try:
            response = self.session.post(
                f"{self.base_url}/anomaly",
                json=payload,
                timeout=TIMEOUT
            )
            self.print_response(response)
            return response.status_code == 200
        except Exception as e:
            print(f"ERROR: {e}")
            return False
    
    def test_invalid_input(self) -> bool:
        """Test error handling with invalid input."""
        self.print_divider("ERROR HANDLING TEST - INVALID INPUT")
        
        # Missing required fields
        payload = {
            "duration": 1000,
            "packet_count": 10
            # Missing other required fields
        }
        
        print("Payload (invalid - missing fields):")
        print(json.dumps(payload, indent=2))
        print("\nResponse (should be 422 Unprocessable Entity):")
        
        try:
            response = self.session.post(
                f"{self.base_url}/predict",
                json=payload,
                timeout=TIMEOUT
            )
            print(f"Status Code: {response.status_code}")
            print(response.text[:500])
            return response.status_code == 422
        except Exception as e:
            print(f"ERROR: {e}")
            return False
    
    def test_explainability(self) -> bool:
        """Test SHAP explainability endpoint."""
        self.print_divider("EXPLAINABILITY TEST - SHAP VALUES")
        
        payload = {
            "duration": 1000,
            "packet_count": 50,
            "byte_count": 5000,
            "src_port": 12345,
            "dst_port": 80,
            "protocol": 6
        }
        
        print("Payload:")
        print(json.dumps(payload, indent=2))
        print("\nResponse:")
        
        try:
            response = self.session.post(
                f"{self.base_url}/explain",
                json=payload,
                timeout=TIMEOUT
            )
            self.print_response(response)
            
            if response.status_code == 200:
                data = response.json()
                # Validate response structure
                required_fields = ['prediction', 'confidence', 'top_features', 'reason']
                if all(field in data for field in required_fields):
                    print("\n[SUCCESS] SHAP explainability test passed")
                    return True
                else:
                    print(f"\n[ERROR] Missing required fields. Expected: {required_fields}")
                    return False
            return False
        except Exception as e:
            print(f"ERROR: {e}")
            return False
    
    def test_docs(self) -> bool:
        """Test documentation endpoints."""
        self.print_divider("API DOCUMENTATION")
        
        print("Interactive API documentation available at:")
        print(f"  Swagger UI: {self.base_url}/docs")
        print(f"  ReDoc: {self.base_url}/redoc")
        print("\nOpenAPI schema:")
        print(f"  {self.base_url}/openapi.json")
        
        return True
    
    def run_all_tests(self) -> Dict[str, bool]:
        """Run all test cases."""
        self.print_divider("NETWORK INTRUSION DETECTION SYSTEM - API TEST SUITE")
        print(f"API Base URL: {self.base_url}")
        print(f"Timeout: {TIMEOUT}s")
        
        results = {}
        
        # Core tests
        results['Health Check'] = self.test_health()
        if not results['Health Check']:
            print("\nERROR: Cannot connect to API server. Aborting remaining tests.")
            return results
        
        results['API Info'] = self.test_info()
        results['Predict - Normal'] = self.test_predict_normal()
        results['Predict - Attack'] = self.test_predict_attack()
        results['Anomaly Detection'] = self.test_anomaly_detection()
        results['Explainability (SHAP)'] = self.test_explainability()
        results['Error Handling'] = self.test_invalid_input()
        results['Documentation'] = self.test_docs()
        
        return results
    
    def print_summary(self, results: Dict[str, bool]) -> None:
        """Print test summary."""
        self.print_divider("TEST SUMMARY")
        
        passed = sum(1 for v in results.values() if v)
        total = len(results)
        
        print(f"\nTests Passed: {passed}/{total}\n")
        
        for test_name, result in results.items():
            status = "[PASS]" if result else "[FAIL]"
            print(f"  {status} {test_name}")
        
        print("\n" + "=" * 70)
        if passed == total:
            print("All tests passed! API is working correctly.")
        else:
            print(f"Some tests failed. Please check the output above.")
        print("=" * 70 + "\n")


def main():
    """Main entry point."""
    tester = APITester()
    results = tester.run_all_tests()
    tester.print_summary(results)


if __name__ == "__main__":
    main()
