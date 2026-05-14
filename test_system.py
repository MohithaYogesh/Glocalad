#!/usr/bin/env python3
"""
GlocalAd System Testing Script
This script helps diagnose issues with the GlocalAd application
"""

import requests
import json
import time
import sys

BASE_URL = "http://localhost:8000/api"

def test_connection():
    """Test if the Django server is running"""
    try:
        response = requests.get(f"{BASE_URL}/")
        print(" Django Server: RUNNING")
        return True
    except requests.exceptions.ConnectionError:
        print(" Django Server: NOT RUNNING")
        return False

def test_login():
    """Test authentication"""
    try:
        response = requests.post(f"{BASE_URL}/auth/login/", json={
            'username': 'demo',
            'password': 'demo123'
        })
        
        if response.status_code == 200:
            data = response.json()
            print(" Authentication: SUCCESS")
            return data.get('access')
        else:
            print(f" Authentication: FAILED ({response.status_code})")
            print(f" Response: {response.text}")
            return None
    except Exception as e:
        print(f" Authentication: ERROR - {str(e)}")
        return None

def test_celery(token):
    """Test if Celery is working"""
    try:
        headers = {'Authorization': f'Bearer {token}'}
        response = requests.post(f"{BASE_URL}/debug/test-celery/", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print(" Celery Test: SUCCESS")
            print(f" Task ID: {data.get('task_id')}")
            return True
        else:
            print(f" Celery Test: FAILED ({response.status_code})")
            print(f" Response: {response.text}")
            return False
    except Exception as e:
        print(f" Celery Test: ERROR - {str(e)}")
        return False

def test_job_creation(token):
    """Test job creation"""
    try:
        headers = {'Authorization': f'Bearer {token}'}
        job_data = {
            'product_name': 'Test Product',
            'product_description': 'This is a test product for debugging',
            'target_culture': 'American',
            'target_platform': 'tiktok'
        }
        
        response = requests.post(f"{BASE_URL}/", json=job_data, headers=headers)
        
        if response.status_code == 201:
            data = response.json()
            print(f" Job Creation: SUCCESS")
            print(f" Job ID: {data.get('id')}")
            print(f" Status: {data.get('status')}")
            return data.get('id')
        else:
            print(f" Job Creation: FAILED ({response.status_code})")
            print(f" Response: {response.text}")
            return None
    except Exception as e:
        print(f" Job Creation: ERROR - {str(e)}")
        return None

def test_job_status(token, job_id):
    """Test job status polling"""
    try:
        headers = {'Authorization': f'Bearer {token}'}
        response = requests.get(f"{BASE_URL}/{job_id}/status/", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print(f" Job Status: {data.get('status')} ({data.get('progress_percentage')}%)")
            return data
        else:
            print(f" Job Status: FAILED ({response.status_code})")
            return None
    except Exception as e:
        print(f" Job Status: ERROR - {str(e)}")
        return None

def test_debug_jobs(token):
    """Test debug jobs endpoint"""
    try:
        headers = {'Authorization': f'Bearer {token}'}
        response = requests.get(f"{BASE_URL}/debug/jobs/", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            jobs = data.get('jobs', [])
            print(f" Total Jobs: {len(jobs)}")
            for job in jobs:
                print(f"  - Job {job['id']}: {job['status']} ({job['progress_percentage']}%)")
            return jobs
        else:
            print(f" Debug Jobs: FAILED ({response.status_code})")
            return []
    except Exception as e:
        print(f" Debug Jobs: ERROR - {str(e)}")
        return []

def monitor_job(token, job_id, max_wait=60):
    """Monitor a job's progress"""
    print(f"\n Monitoring Job {job_id} (max {max_wait}s)...")
    
    start_time = time.time()
    while time.time() - start_time < max_wait:
        status_data = test_job_status(token, job_id)
        if not status_data:
            break
            
        status = status_data.get('status')
        progress = status_data.get('progress_percentage', 0)
        
        print(f"  Status: {status} ({progress}%)")
        
        if status in ['completed', 'failed']:
            print(f"  Final Status: {status}")
            if status == 'failed' and status_data.get('error_message'):
                print(f"  Error: {status_data['error_message']}")
            break
            
        time.sleep(5)
    
    if time.time() - start_time >= max_wait:
        print("  Monitoring timeout reached")

def main():
    print(" GlocalAd System Test")
    print("=" * 40)
    
    # Test basic connectivity
    if not test_connection():
        print("\n ERROR: Django server is not running!")
        print(" Please start the server with: python manage.py runserver")
        sys.exit(1)
    
    # Test authentication
    token = test_login()
    if not token:
        print("\n ERROR: Authentication failed!")
        print(" Please create a demo user with: python manage.py setup_demo")
        sys.exit(1)
    
    # Test Celery
    if not test_celery(token):
        print("\n WARNING: Celery test failed!")
        print(" Please check that Celery worker is running:")
        print("  celery -A glocalad worker --loglevel=info")
    
    # Test debug jobs
    print("\n Current Jobs:")
    existing_jobs = test_debug_jobs(token)
    
    # Test job creation
    print("\n Testing Job Creation:")
    job_id = test_job_creation(token)
    
    if job_id:
        # Monitor the new job
        monitor_job(token, job_id)
    
    print("\n Test Summary:")
    print(" 1. Make sure all services are running:")
    print("    - Django: python manage.py runserver")
    print("    - Celery: celery -A glocalad worker --loglevel=info")
    print("    - Redis: redis-server")
    print("    - PostgreSQL: postgres service should be running")
    print(" 2. Check environment variables in .env file")
    print(" 3. Verify API keys are set (OPENAI_API_KEY or GROQ_API_KEY)")
    print(" 4. Check Docker containers if using docker-compose")

if __name__ == "__main__":
    main()
