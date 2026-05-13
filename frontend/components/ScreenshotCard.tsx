import { Job } from "@/types/job";

interface ScreenshotCardProps {
  job: Job | null;
}

export default function ScreenshotCard({
  job,
}: ScreenshotCardProps) {

  if (
    !job ||
    !job.screenshot_path
  ) {
    return null;
  }

  const imageUrl =
    `http://127.0.0.1:8000/${job.screenshot_path}`;

  return (
    <div className="mt-8 rounded-xl border border-zinc-800 bg-zinc-900 p-6">

      <h2 className="text-xl font-semibold">
        Captured Screenshot
      </h2>

      <div className="mt-6 overflow-hidden rounded-lg border border-zinc-800">

        <img
          src={imageUrl}
          alt="Automation Screenshot"
          className="w-full"
        />

      </div>

    </div>
  );
}