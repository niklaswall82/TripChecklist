import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useState } from "react";

import { addItem, checkOffItem, deleteItem, deleteTrip, generateMoreItems, getTrip, scoreItem } from "@/api/generated/sdk.gen";
import type { ItemOut } from "@/api/generated/types.gen";
import { unwrap } from "@/api/unwrap";

const tripQuery = (tripId: string) => ({
  queryKey: ["trip", tripId],
  queryFn: () => unwrap(getTrip({ path: { trip_id: tripId }, throwOnError: true, timeout: 120_000 })),
});

const FILTERS = [
  { key: "all", label: "All" },
  { key: "popular", label: "Popular" },
  { key: "hidden-gem", label: "Hidden gems" },
  { key: "added-by-user", label: "Added by us" },
  { key: "open", label: "To visit" },
  { key: "done", label: "Visited" },
] as const;

type FilterKey = (typeof FILTERS)[number]["key"];

function matches(item: ItemOut, filter: FilterKey): boolean {
  if (filter === "all") return true;
  if (filter === "open") return !item.checked_off;
  if (filter === "done") return item.checked_off;
  return item.tag === filter;
}

function currentPosition(): Promise<GeolocationPosition> {
  return new Promise((resolve, reject) => {
    if (!("geolocation" in navigator)) {
      reject(new Error("This browser does not support location."));
      return;
    }
    navigator.geolocation.getCurrentPosition(resolve, (err) => reject(new Error(err.message || "Location unavailable.")), {
      enableHighAccuracy: true,
      timeout: 15_000,
      maximumAge: 0,
    });
  });
}

const Stars = ({ item, onScore }: { item: ItemOut; onScore: (score: number) => void }) => (
  <span className="flex gap-0.5">
    {[1, 2, 3, 4, 5].map((score) => (
      <button
        key={score}
        type="button"
        aria-label={`Score ${score}`}
        onClick={() => onScore(score)}
        className={score <= (item.score ?? 0) ? "text-amber-500" : "text-neutral-300 hover:text-amber-300"}
      >
        ★
      </button>
    ))}
  </span>
);

const ItemRow = ({
  item,
  tripId,
  onError,
}: {
  item: ItemOut;
  tripId: string;
  onError: (message: string) => void;
}) => {
  const queryClient = useQueryClient();
  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ["trip", tripId] });
    queryClient.invalidateQueries({ queryKey: ["trips"] });
  };

  const checkOff = useMutation({
    mutationFn: async () => {
      const position = await currentPosition();
      return unwrap(
        checkOffItem({
          path: { trip_id: tripId, item_id: item.id },
          body: { latitude: position.coords.latitude, longitude: position.coords.longitude },
          throwOnError: true,
        }),
      );
    },
    onSuccess: invalidate,
    onError: (err: Error) => onError(err.message),
  });

  const score = useMutation({
    mutationFn: (value: number) =>
      unwrap(scoreItem({ path: { trip_id: tripId, item_id: item.id }, body: { score: value }, throwOnError: true })),
    onSuccess: invalidate,
    onError: (err: Error) => onError(err.message),
  });

  const remove = useMutation({
    mutationFn: () => unwrap(deleteItem({ path: { trip_id: tripId, item_id: item.id }, throwOnError: true })),
    onSuccess: invalidate,
    onError: (err: Error) => onError(err.message),
  });

  const tagLabel = item.tag === "popular" ? "Popular" : item.tag === "hidden-gem" ? "Hidden gem" : "Added by us";

  return (
    <li className="flex items-start gap-3 rounded-lg border border-neutral-200 p-3">
      <input
        type="checkbox"
        checked={item.checked_off}
        disabled={checkOff.isPending}
        onChange={() => {
          if (item.checked_off) return;
          checkOff.mutate();
        }}
        aria-label={`Mark ${item.name} visited`}
        className="mt-1 size-5"
      />
      <div className="flex-1">
        <div className="flex flex-wrap items-baseline gap-2">
          <span className={item.checked_off ? "font-medium line-through" : "font-medium"}>{item.name}</span>
          <span className="rounded bg-neutral-100 px-1.5 py-0.5 text-xs text-neutral-600">{tagLabel}</span>
          {item.verified && <span className="text-xs text-green-700" title="GPS-verified">✓ GPS</span>}
        </div>
        {item.description && <p className="mt-1 text-sm text-neutral-600">{item.description}</p>}
        <div className="mt-2 flex items-center gap-3">
          {item.verified ? (
            <Stars item={item} onScore={(value) => score.mutate(value)} />
          ) : (
            <span className="text-xs text-neutral-400">Score after a GPS-verified visit</span>
          )}
          {item.checked_off && item.visited_at && (
            <span className="text-xs text-neutral-400">{new Date(item.visited_at).toLocaleString()}</span>
          )}
          <button type="button" onClick={() => remove.mutate()} className="ml-auto text-xs text-red-500 hover:underline">
            Remove
          </button>
        </div>
      </div>
    </li>
  );
};

const Trip = () => {
  const { tripId } = Route.useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { data: trip, isLoading } = useQuery(tripQuery(tripId));
  const [filter, setFilter] = useState<FilterKey>("all");
  const [error, setError] = useState<string | null>(null);
  const [newName, setNewName] = useState("");
  const [newDescription, setNewDescription] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ["trip", tripId] });
    queryClient.invalidateQueries({ queryKey: ["trips"] });
  };

  const add = useMutation({
    mutationFn: () =>
      unwrap(
        addItem({
          path: { trip_id: tripId },
          body: { name: newName.trim(), description: newDescription.trim() },
          throwOnError: true,
        }),
      ),
    onSuccess: () => {
      setNewName("");
      setNewDescription("");
      setError(null);
      invalidateAll();
    },
    onError: (err: Error) => setError(err.message),
  });

  const generateMore = useMutation({
    mutationFn: () =>
      unwrap(generateMoreItems({ path: { trip_id: tripId }, body: { count: 5 }, throwOnError: true, timeout: 120_000 })),
    onSuccess: (result) => {
      setError(null);
      setNotice(
        result.unmatched.length > 0
          ? `Added ${result.items_added} suggestions (${result.unmatched.length} could not be matched to a place).`
          : `Added ${result.items_added} suggestions.`,
      );
      invalidateAll();
    },
    onError: (err: Error) => setError(err.message),
  });

  const removeTrip = useMutation({
    mutationFn: () => unwrap(deleteTrip({ path: { trip_id: tripId }, throwOnError: true })),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["trips"] });
      navigate({ to: "/" });
    },
    onError: (err: Error) => setError(err.message),
  });

  if (isLoading || !trip) {
    return (
      <main className="mx-auto flex min-h-full max-w-2xl flex-col justify-center p-8">
        <p className="text-neutral-500">Loading trip…</p>
      </main>
    );
  }

  const visible = trip.items.filter((item) => matches(item, filter));

  return (
    <main className="mx-auto flex min-h-full max-w-2xl flex-col gap-5 p-8">
      <Link to="/" className="text-sm text-neutral-500 hover:underline">
        ← All trips
      </Link>
      <div className="flex items-baseline justify-between gap-2">
        <h1 className="text-2xl font-semibold">{trip.name || trip.location}</h1>
        <button type="button" onClick={() => removeTrip.mutate()} className="text-xs text-red-500 hover:underline">
          Delete trip
        </button>
      </div>
      <p className="text-sm text-neutral-500">
        {trip.location} · {trip.items.filter((item) => item.checked_off).length}/{trip.items.length} visited
      </p>

      <div className="flex flex-wrap gap-2">
        {FILTERS.map((entry) => (
          <button
            key={entry.key}
            type="button"
            onClick={() => setFilter(entry.key)}
            className={
              filter === entry.key
                ? "rounded-full bg-neutral-900 px-3 py-1 text-sm text-white"
                : "rounded-full bg-neutral-100 px-3 py-1 text-sm hover:bg-neutral-200"
            }
          >
            {entry.label}
          </button>
        ))}
      </div>

      {(error || notice) && (
        <p className={`text-sm ${error ? "text-red-600" : "text-green-700"}`}>{error ?? notice}</p>
      )}

      <ul className="flex flex-col gap-3">
        {visible.length === 0 && <p className="text-neutral-500">Nothing here.</p>}
        {visible.map((item) => (
          <ItemRow key={item.id} item={item} tripId={tripId} onError={setError} />
        ))}
      </ul>

      <section className="flex flex-col gap-3 rounded-lg border border-neutral-200 p-4">
        <h2 className="font-medium">Add a place</h2>
        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            value={newName}
            onChange={(event) => setNewName(event.target.value)}
            placeholder="Name, e.g. Miradouro da Senhora do Monte"
            className="flex-1 rounded border border-neutral-300 px-3 py-2"
          />
          <button
            type="button"
            disabled={add.isPending || newName.trim() === ""}
            onClick={() => add.mutate()}
            className="rounded bg-neutral-900 px-4 py-2 text-white disabled:opacity-50"
          >
            {add.isPending ? "Adding…" : "Add"}
          </button>
        </div>
        <input
          value={newDescription}
          onChange={(event) => setNewDescription(event.target.value)}
          placeholder="Description (optional)"
          className="rounded border border-neutral-300 px-3 py-2"
        />
        <button
          type="button"
          disabled={generateMore.isPending}
          onClick={() => generateMore.mutate()}
          className="self-start rounded border border-neutral-300 px-4 py-2 text-sm disabled:opacity-50"
        >
          {generateMore.isPending ? "Curating…" : "Add 5 AI suggestions"}
        </button>
      </section>
    </main>
  );
};

export const Route = createFileRoute("/trips/$tripId")({
  component: Trip,
});
