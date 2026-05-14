import requests
import time

def monitor_job_progress():
    print("Monitoring job progress...")
    
    # Login and get token
    auth_response = requests.post('http://127.0.0.1:8000/api/auth/login/', 
                               json={'username':'demo','password':'demo123'})
    token = auth_response.json()['access']
    headers = {'Authorization': f'Bearer {token}'}
    
    # Get the latest job
    response = requests.get('http://127.0.0.1:8000/api/', headers=headers)
    if response.status_code == 200:
        jobs = response.json()['results']
        if jobs:
            latest_job = max(jobs, key=lambda x: x['id'])
            job_id = latest_job['id']
            print(f"Monitoring job {job_id}: {latest_job['status']} ({latest_job['progress_percentage']}%)")
            
            # Monitor progress for 60 seconds
            for i in range(20):  # 20 * 3 = 60 seconds
                time.sleep(3)
                
                status_response = requests.get(f'http://127.0.0.1:8000/api/{job_id}/status/', headers=headers)
                if status_response.status_code == 200:
                    status = status_response.json()
                    print(f"  Time {i*3}s: {status['status']} ({status['progress_percentage']}%)")
                    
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
            print("No jobs found")
    else:
        print("Failed to get jobs")

if __name__ == "__main__":
    monitor_job_progress()
