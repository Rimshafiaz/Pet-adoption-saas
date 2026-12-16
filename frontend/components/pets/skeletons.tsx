const BLOCK = "animate-pulse rounded-card bg-sand";

export function PetGridSkeleton() {
  return (
    <div role="status" aria-label="Loading pets">
      <div className={`mb-6 h-12 ${BLOCK}`} />
      <div className="mb-4 h-5 w-48 animate-pulse rounded-full bg-sand" />
      <div className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,max(14rem,calc((100%-4.5rem)/4))),1fr))] gap-6">
        {Array.from({ length: 8 }, (_, i) => (
          <div key={i} className={`aspect-[4/5] ${BLOCK}`} />
        ))}
      </div>
    </div>
  );
}

export function PetDetailSkeleton() {
  return (
    <div role="status" aria-label="Loading pet" className="grid gap-6">
      <div className="grid gap-6 min-[56rem]:grid-cols-[minmax(0,min(27rem,45%))_minmax(0,1fr)]">
        <div className={`aspect-[4/3] w-full max-w-[27rem] ${BLOCK}`} />
        <div className="grid content-start gap-3">
          <div className="h-12 w-2/3 animate-pulse rounded-control bg-sand" />
          <div className={`h-40 ${BLOCK}`} />
        </div>
      </div>
      <div className={`h-64 ${BLOCK}`} />
    </div>
  );
}
