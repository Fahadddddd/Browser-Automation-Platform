"use client";

import { useState } from "react";

interface JobFormProps {
  onSubmit: (url: string, goal: string) => Promise<void>;
  loading: boolean;
}

export default function JobForm({
  onSubmit,
  loading,
}: JobFormProps) {
  const [url, setUrl] = useState("");
  const [goal, setGoal] = useState("");

  async function handleSubmit(
    e: React.FormEvent<HTMLFormElement>
  ) {
    e.preventDefault();

    if (!url || !goal) return;

    await onSubmit(url, goal);
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="mt-10 space-y-4"
    >
      <div>
        <label className="block text-sm mb-2">
          URL
        </label>

        <input
          type="text"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://books.toscrape.com"
          className="w-full rounded-lg bg-zinc-900 border border-zinc-700 px-4 py-3 outline-none"
        />
      </div>

      <div>
        <label className="block text-sm mb-2">
          Goal
        </label>

        <input
          type="text"
          value={goal}
          onChange={(e) => setGoal(e.target.value)}
          placeholder="Extract page title"
          className="w-full rounded-lg bg-zinc-900 border border-zinc-700 px-4 py-3 outline-none"
        />
      </div>

      <button
        type="submit"
        disabled={loading}
        className="rounded-lg bg-white text-black px-6 py-3 font-medium disabled:opacity-50"
      >
        {loading ? "Running..." : "Run Automation"}
      </button>
    </form>
  );
}