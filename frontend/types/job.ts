export interface CreateJobPayload {
    url: string;
    goal: string;
  }
  
  export interface CreateJobResponse {
    job_id: string;
  }
  
  export interface Job {
    id: string;
    url: string;
    goal: string;
  
    status: string;
  
    result: {
      title: string;
      url: string;
    };
  
    screenshot_path?: string;
  
    created_at: string;
    updated_at: string;
  }