import { Job } from "@/types/job";

interface ResultCardProps {
  job: Job | null;

  onRetry: (
    url: string,
    goal: string
  ) => void;

  retrying: boolean;
}

export default function ResultCard({
  job,
  onRetry,
  retrying,
}: ResultCardProps) {

  if (!job) return null;

  const isFailed =
    job.status === "FAILED";

  return (
    <div className="mt-8 rounded-xl border border-zinc-800 bg-zinc-900 p-6">

      <div className="flex items-center justify-between gap-4">

        <h2 className="text-xl font-semibold">
          Job Result
        </h2>

        <button
          onClick={() =>
            onRetry(
              job.url,
              job.goal
            )
          }
          disabled={retrying}
          className="rounded-lg bg-white px-4 py-2 text-sm font-medium text-black transition hover:opacity-80 disabled:opacity-50"
        >
          {retrying
            ? "Retrying..."
            : "Run Again"}
        </button>

      </div>

      <div className="mt-6 space-y-4">

        <div>
          <p className="text-sm text-zinc-500">
            Status
          </p>

          <p
            className={`mt-1 font-medium ${
              isFailed
                ? "text-red-400"
                : "text-green-400"
            }`}
          >
            {job.status}
          </p>
        </div>

        <div>
          <p className="text-sm text-zinc-500">
            URL
          </p>

          <p className="mt-1 break-all">
            {job.url}
          </p>
        </div>

        <div>
          <p className="text-sm text-zinc-500">
            Goal
          </p>

          <p className="mt-1">
            {job.goal}
          </p>
        </div>

        {job.result && (
          <div>
            <p className="text-sm text-zinc-500">
              Extracted Title
            </p>

            <p className="mt-1">
              {job.result.title}
            </p>
          </div>
        )}

        {isFailed && (
          <div className="rounded-lg border border-red-500/20 bg-red-500/10 p-4">

            <p className="text-sm text-red-300">
              Automation failed.
              Try rerunning the job.
            </p>

          </div>
        )}

      </div>

    </div>
  );
}