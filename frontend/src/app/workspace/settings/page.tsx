import React from "react";

export default function WorkspaceSettings() {
  return (
    <div className="flex flex-col flex-1 items-center justify-center p-8 bg-[#fafafa] min-h-screen text-center">
      <div className="max-w-md space-y-4">
        <h1 className="text-3xl font-sans font-semibold text-zinc-900">Workspace Settings</h1>
        <p className="text-sm text-zinc-500 font-sans leading-relaxed">
          Configure API credentials, Gemini model parameters, and your connected Elasticsearch indexes.
        </p>
      </div>
    </div>
  );
}
