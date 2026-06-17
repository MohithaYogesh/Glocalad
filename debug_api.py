import requests
import json

def test_api_endpoints():
    # Updated test script
    print("Testing API endpoints... (updated)")
    
    # Test 1: Login endpoint
    try:
        response = requests.post('http://127.0.0.1:8000/api/auth/login/', 
                               json={'username':'demo','password':'demo123'})
        print(f'Login - Status: {response.status_code}')
        print(f'Login - Content-Type: {response.headers.get("content-type")}')
        
        if response.status_code == 200:
            token = response.json()['access']
            print('Login successful!')
            
            # Test 2: Main API endpoint with token
            headers = {'Authorization': f'Bearer {token}'}
            response = requests.get('http://127.0.0.1:8000/api/', headers=headers)
            print(f'API - Status: {response.status_code}')
            print(f'API - Content-Type: {response.headers.get("content-type")}')
            
            if response.status_code == 200 and 'application/json' in response.headers.get('content-type', ''):
                data = response.json()
                print(f'API Response: {len(data.get("results", []))} jobs found')
                
                # Test 3: Create new job
                job_data = {
                    'product_name': 'Debug Test Product',
                    'product_description': 'Test for debugging',
                    'target_culture': 'American',
                    'target_platform': 'tiktok'
                }
                
                response = requests.post('http://127.0.0.1:8000/api/', json=job_data, headers=headers)
                print(f'Create Job - Status: {response.status_code}')
                
                if response.status_code == 201:
                    job = response.json()
                    print(f'Job created: {job["id"]}')
                    print(f'Job status: {job["status"]} ({job["progress_percentage"]}%)')
                    
                    # Test 4: Check job status
                    response = requests.get(f'http://127.0.0.1:8000/api/{job["id"]}/status/', headers=headers)
                    print(f'Status Check - Status: {response.status_code}')
                    
                    if response.status_code == 200:
                        status = response.json()
                        print(f'Job Status: {status["status"]} ({status["progress_percentage"]}%)')
                    
                    return True
                else:
                    print(f'Create Job Error: {response.text[:200]}')
            else:
                print(f'API Error: {response.text[:200]}')
        else:
            print(f'Login Error: {response.text[:200]}')
            
    except Exception as e:
        print(f'Error: {e}')
        return False
    
    return False

if __name__ == "__main__":
    test_api_endpoints()