import { AutomationEvent } from "../types/event";

interface EventLogProps {
  events: AutomationEvent[];
}

export default function EventLog({
  events,
}: EventLogProps) {
  return (
    <div className="mt-8 rounded-xl border border-zinc-800 bg-zinc-900 p-6">

      <h2 className="text-xl font-semibold">
        Live Event Log
      </h2>

      <div className="mt-6 space-y-3">

        {events.length === 0 && (
          <p className="text-sm text-zinc-500">
            No events yet
          </p>
        )}

        {events.map((event, index) => (
          <div
            key={`${event.timestamp}-${index}`}
            className="rounded-lg border border-zinc-800 bg-black p-4"
          >
            <div className="flex items-center justify-between gap-4">

              <p className="font-medium text-sm">
                {event.type}
              </p>

              <p className="text-xs text-zinc-500">
                {new Date(event.timestamp).toLocaleTimeString()}
              </p>

            </div>

            <p className="mt-2 text-sm text-zinc-300 break-words">
              {event.message}
            </p>

          </div>
        ))}

      </div>
    </div>
  );
}