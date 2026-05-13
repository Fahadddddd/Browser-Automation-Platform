"use client";

import { useEffect, useState } from "react";

import JobForm from "@/components/JobForm";
import EventLog from "@/components/EventLog";
import ResultCard from "@/components/ResultCard";
import ScreenshotCard from "@/components/ScreenshotCard";

import { createJob, getJob } from "@/lib/api";

import { AutomationEvent } from "@/types/event";
import { Job } from "@/types/job";

export default function Home() {

  const [loading, setLoading] = useState(false);
  const [retrying, setRetrying] =
  useState(false);

  const [jobId, setJobId] = useState("");

  const [events, setEvents] = useState<
    AutomationEvent[]
  >([]);

  const [job, setJob] = useState<Job | null>(
    null
  );

  useEffect(() => {

    if (!jobId) return;

    const ws = new WebSocket(
      `ws://127.0.0.1:8000/ws/${jobId}`
    );

    ws.onopen = () => {
      console.log("WebSocket connected");
    };

    ws.onmessage = async (event) => {

      const data: AutomationEvent = JSON.parse(
        event.data
      );

      setEvents((prev) => [...prev, data]);

      if (
        data.type === "job.completed" ||
        data.type === "job.failed"
      ) {
      
        let attempts = 0;
      
        while (attempts < 10) {
      
          const completedJob = await getJob(
            jobId
          );
      
          if (
            completedJob.status ===
                "COMPLETED" ||
            completedJob.status ===
                "FAILED"
          ) {
      
            setJob(completedJob);
      
            break;
          }
      
          attempts++;
      
          await new Promise((resolve) =>
            setTimeout(resolve, 300)
          );
        }
      }
    };

    ws.onerror = (error) => {
      console.error("WebSocket error:", error);
    };

    ws.onclose = () => {
      console.log("WebSocket disconnected");
    };

    return () => {
      ws.close();
    };

  }, [jobId]);

  async function handleCreateJob(
    url: string,
    goal: string
  ) {
    try {

      setLoading(true);

      setEvents([]);

      setJob(null);

      const response = await createJob({
        url,
        goal,
      });

      setJobId(response.job_id);

    } catch (error) {

      console.error(error);

      alert("Failed to create job");

    } finally {

      setLoading(false);
    }
  }

  async function handleRetry(
    url: string,
    goal: string
  ) {
  
    try {
  
      setRetrying(true);
  
      setEvents([]);
  
      setJob(null);
  
      const response = await createJob({
        url,
        goal,
      });
  
      setJobId(response.job_id);
  
    } catch (error) {
  
      console.error(error);
  
      alert("Retry failed");
  
    } finally {
  
      setRetrying(false);
    }
  }

  return (
    <main className="min-h-screen bg-black text-white p-10">

      <div className="max-w-4xl mx-auto">

        <h1 className="text-4xl font-bold">
          Browser Automation Dashboard
        </h1>

        <p className="text-gray-400 mt-4">
          Event-driven browser automation system
        </p>

        <JobForm
          onSubmit={handleCreateJob}
          loading={loading}
        />

        {jobId && (
          <div className="mt-8 rounded-lg border border-zinc-800 bg-zinc-900 p-4">

            <p className="text-sm text-zinc-400">
              Current Job ID
            </p>

            <p className="mt-2 font-mono text-sm break-all">
              {jobId}
            </p>

          </div>
        )}

        <EventLog events={events} />

        <ResultCard
          job={job}
          onRetry={handleRetry}
          retrying={retrying}
        />

        <ScreenshotCard job={job} />

      </div>

    </main>
  );
}