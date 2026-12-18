import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";

import { createTrip, listTrips } from "@/api/generated/sdk.gen";
import type { TripSummary } from "@/api/generated/types.gen";
import { unwrap } from "@/api/unwrap";
import { useAppName } from "@/app-name";

const tripsQuery = {
  queryKey: ["trips"],
  queryFn: () => unwrap(listTrips({ throwOnError: true })),
};

const TripCard = ({ trip }: { trip: TripSummary }) => (
  <Link
    to="/trips/$tripId"
    params={{ tripId: trip.id }}
    className="block rounded-lg border border-neutral-200 p-4 transition hover:border-neutral-400"
  >
    <div className="flex items-baseline justify-between gap-2">
      <h2 className="text-lg font-semibold">{trip.name || trip.location}</h2>
      <span className="text-sm text-neutral-500">
        {trip.done_count}/{trip.item_count} visited
      </span>
    </div>
    <p className="text-sm text-neutral-500">{trip.location}</p>
  </Link>
);

const Home = () => {
  const appName = useAppName();
  const queryClient = useQueryClient();
  const { data: trips = [], isLoading } = useQuery(tripsQuery);
  const [location, setLocation] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);

  const create = useMutation({
    mutationFn: (body: { location: string; name: string | null }) =>
      unwrap(createTrip({ body, throwOnError: true, timeout: 120_000 })),
    onSuccess: () => {
      setLocation("");
      setName("");
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["trips"] });
    },
    onError: (err: Error) => setError(err.message),
  });

  return (
    <main className="mx-auto flex min-h-full max-w-2xl flex-col gap-6 p-8">
      <h1 className="text-3xl font-semibold">{appName}</h1>

      <form
        className="flex flex-col gap-3 rounded-lg border border-neutral-200 p-4"
        onSubmit={(event) => {
          event.preventDefault();
          if (location.trim()) create.mutate({ location: location.trim(), name: name.trim() || null });
        }}
      >
        <label className="flex flex-col gap-1 text-sm">
          Where are you going?
          <input
            value={location}
            onChange={(event) => setLocation(event.target.value)}
            placeholder="Lisbon"
            className="rounded border border-neutral-300 px-3 py-2"
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Trip name (optional)
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Summer trip"
            className="rounded border border-neutral-300 px-3 py-2"
          />
        </label>
        <button
          type="submit"
          disabled={create.isPending || location.trim() === ""}
          className="rounded bg-neutral-900 px-4 py-2 text-white disabled:opacity-50"
        >
          {create.isPending ? "Building your list…" : "Create trip"}
        </button>
        {create.isPending && (
          <p className="text-sm text-neutral-500">
            Curating popular sights and hidden gems — this can take half a minute.
          </p>
        )}
        {error && <p className="text-sm text-red-600">{error}</p>}
      </form>

      {isLoading ? (
        <p className="text-neutral-500">Loading trips…</p>
      ) : (
        <section className="flex flex-col gap-3">
          {trips.length === 0 && <p className="text-neutral-500">No trips yet — create one above.</p>}
          {trips.map((trip) => (
            <TripCard key={trip.id} trip={trip} />
          ))}
        </section>
      )}
    </main>
  );
};

export const Route = createFileRoute("/")({
  component: Home,
});
