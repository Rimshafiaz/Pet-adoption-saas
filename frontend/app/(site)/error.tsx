"use client";

import { ErrorState, PageHeading } from "@/components/ui/states";

export default function SiteError({ retry }: { error: Error & { digest?: string }; retry: () => void }) {
  return (
    <>
      <PageHeading title="Something went wrong" />
      <ErrorState
        title="This page couldn’t load"
        message="It may be a temporary problem. Try again, or come back in a moment."
        onRetry={retry}
      />
    </>
  );
}
