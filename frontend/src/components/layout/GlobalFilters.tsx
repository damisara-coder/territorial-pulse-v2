import { useMemo } from "react";

import { useGlobalSelection } from "../../context/GlobalSelection";
import { usePanel } from "../../hooks/usePanel";
import { profileGroups } from "../../lib/engine";
import { cn } from "../../lib/cn";

const selectClass =
  "rounded-control border border-line bg-surface-2/80 px-2.5 py-1.5 text-small text-ink transition-colors hover:border-control max-w-44";

/** Filtres partagés par toutes les vues : territoire en focus et profil (typologie du moteur). */
export function GlobalFilters({ className }: { className?: string }) {
  const { focusId, profile, setFocus, setProfile } = useGlobalSelection();
  const { territories, rows } = usePanel();
  const profiles = useMemo(() => profileGroups(rows.data ?? []), [rows.data]);
  const items = territories.data?.items ?? [];

  return (
    <div className={cn("flex items-center gap-2", className)}>
      <label className="sr-only" htmlFor="global-focus">
        Territoire en focus
      </label>
      <select id="global-focus" className={cn(selectClass, focusId && "border-focus/60 text-focus-strong")} value={focusId ?? ""} onChange={(e) => setFocus(e.target.value || null)}>
        <option value="">Aucun territoire en focus</option>
        {items.map((t) => (
          <option key={t.territory_id} value={t.territory_id}>
            {t.territory_name}
          </option>
        ))}
      </select>
      {profiles.length > 0 && (
        <>
          <label className="sr-only" htmlFor="global-profile">
            Profil de territoire
          </label>
          <select id="global-profile" className={selectClass} value={profile ?? ""} onChange={(e) => setProfile(e.target.value || null)}>
            <option value="">Tous les profils</option>
            {profiles.map((group) => (
              <option key={group.name} value={group.name}>
                {group.name} ({group.territoryIds.length})
              </option>
            ))}
          </select>
        </>
      )}
    </div>
  );
}
