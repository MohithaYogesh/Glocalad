import requests
import json
import time

def test_api():
    print("Testing GlocalAd API...")
    
    # Login
    print("1. Testing login...")
    response = requests.post('http://localhost:8000/api/auth/login/', 
                           json={'username':'demo','password':'demo123'})
    
    if response.status_code == 200:
        token = response.json()['access']
        print("   Login successful!")
    else:
        print(f"   Login failed: {response.text}")
        return
    
    # Create test job
    print("2. Creating test job...")
    headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
    job_data = {
        'product_name': 'Test Product',
        'product_description': 'Test description for debugging',
        'target_culture': 'American',
        'target_platform': 'tiktok'
    }
    
    response = requests.post('http://localhost:8000/api/', json=job_data, headers=headers)
    
    if response.status_code == 201:
        job = response.json()
        job_id = job['id']
        print(f"   Job created: {job_id}")
        print(f"   Initial status: {job['status']}")
        
        # Monitor progress
        print("3. Monitoring job progress...")
        for i in range(10):  # Check for 30 seconds
            time.sleep(3)
            
            status_response = requests.get(f'http://localhost:8000/api/{job_id}/status/', headers=headers)
            if status_response.status_code == 200:
                status = status_response.json()
                print(f"   Status: {status['status']} ({status['progress_percentage']}%)")
                
                if status['status'] in ['completed', 'failed']:
                    print(f"   Final status: {status['status']}")
                    if status['status'] == 'failed' and status.get('error_message'):
                        print(f"   Error: {status['error_message']}")
                    break
            else:
                print(f"   Status check failed: {status_response.text}")
                break
        else:
            print("   Monitoring timeout reached")
            
    else:
        print(f"   Job creation failed: {response.text}")

if __name__ == "__main__":
    test_api()
