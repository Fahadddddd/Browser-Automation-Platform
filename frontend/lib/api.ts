import { CreateJobPayload, CreateJobResponse,Job } from "@/types/job";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

export async function createJob(
  payload: CreateJobPayload
): Promise<CreateJobResponse> {
  const response = await fetch(`${API_BASE_URL}/jobs`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error("Failed to create job");
  }

  return response.json();
}

export async function getJob(
    jobId: string
  ): Promise<Job> {
  
    const response = await fetch(
      `${API_BASE_URL}/jobs/${jobId}`
    );
  
    if (!response.ok) {
      throw new Error("Failed to fetch job");
    }
  
    return response.json();
  }