import sys
import os
import uuid
sys.path.append(os.getcwd())

from backend.db.job_manager import JobManager

def test_job_manager():
    print("Testing JobManager...")
    try:
        jm = JobManager()
        print("JobManager initialized.")
        
        job_id = str(uuid.uuid4())
        print(f"Creating job {job_id}...")
        jm.create_job(job_id, "Test Topic", "news", "chinese", "Test Description")
        
        print("Getting job...")
        job = jm.get_job(job_id)
        if job and job['id'] == job_id:
            print(f"Job found: {job['title']}")
        else:
            print("Job not found!")
            return
            
        print("Updating job status...")
        jm.update_job_status(job_id, "已完成", 100)
        
        print("Getting all jobs...")
        jobs = jm.get_all_jobs(limit=5)
        print(f"Found {len(jobs)} jobs.")
        
        print("Test passed!")
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_job_manager()
