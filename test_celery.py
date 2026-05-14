import requests
import time

def test_celery_tasks():
    print("Testing Celery task execution...")
    
    # Login and get token
    auth_response = requests.post('http://localhost:8000/api/auth/login/', 
                               json={'username':'demo','password':'demo123'})
    token = auth_response.json()['access']
    headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
    
    # Create a new job
    job_data = {
        'product_name': 'Test Product Celery',
        'product_description': 'Test description for debugging Celery tasks',
        'target_culture': 'American',
        'target_platform': 'tiktok'
    }
    
    print("Creating new job...")
    response = requests.post('http://localhost:8000/api/', json=job_data, headers=headers)
    
    if response.status_code == 201:
        job = response.json()
        job_id = job['id']
        print(f"Job created: {job_id}")
        print(f"Initial status: {job['status']} ({job['progress_percentage']}%)")
        
        # Monitor progress
        print("Monitoring progress...")
        for i in range(10):  # Check for 30 seconds
            time.sleep(3)
            
            status_response = requests.get(f'http://localhost:8000/api/{job_id}/status/', headers=headers)
            if status_response.status_code == 200:
                status = status_response.json()
                print(f"  Check {i+1}: {status['status']} ({status['progress_percentage']}%)")
                
                if status['status'] in ['completed', 'failed']:
                    print(f"  Final status: {status['status']}")
                    if status['status'] == 'failed' and status.get('error_message'):
                        print(f"  Error: {status['error_message']}")
                    break
            else:
                print(f"  Status check failed: {status_response.status_code}")
                break
        else:
            print("  Monitoring timeout reached")
            
    else:
        print(f"Job creation failed: {response.status_code} - {response.text}")

if __name__ == "__main__":
    test_celery_tasks()
