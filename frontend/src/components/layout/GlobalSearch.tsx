import { useEffect, useId, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router";

import { useApiQuery } from "../../hooks/useApiQuery";
import { cn } from "../../lib/cn";
import { endpoints } from "../../services/endpoints";
import { Icon } from "../ui/Icon";

const normalize = (text: string) => text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

/** Recherche d'un territoire par nom ou identifiant ; « / » ou Ctrl+K pour y accéder. */
export function GlobalSearch() {
  const territories = useApiQuery(endpoints.territories());
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const input = useRef<HTMLInputElement | null>(null);
  const listId = useId();

  const results = useMemo(() => {
    const items = territories.data?.items ?? [];
    const q = normalize(query.trim());
    return q ? items.filter((t) => normalize(`${t.territory_name} ${t.territory_id}`).includes(q)) : items;
  }, [territories.data, query]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const typing = event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement || event.target instanceof HTMLSelectElement;
      if ((event.key === "/" && !typing) || (event.key.toLowerCase() === "k" && (event.metaKey || event.ctrlKey))) {
        event.preventDefault();
        input.current?.focus();
        setOpen(true);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const choose = (territoryId: string) => {
    setOpen(false);
    setQuery("");
    input.current?.blur();
    navigate(`/territoires/${encodeURIComponent(territoryId)}?t=${encodeURIComponent(territoryId)}`);
  };

  return (
    <div className="relative w-full max-w-sm">
      <label htmlFor={`${listId}-input`} className="sr-only">
        Rechercher un territoire
      </label>
      <div className="flex items-center gap-2 rounded-control border border-line bg-surface-2/80 px-3 py-1.5 transition-colors focus-within:border-control">
        <Icon name="search" className="size-4 text-ink-3" />
        <input
          ref={input}
          id={`${listId}-input`}
          role="combobox"
          aria-expanded={open}
          aria-controls={listId}
          aria-activedescendant={open && results[active] ? `${listId}-${results[active]?.territory_id}` : undefined}
          autoComplete="off"
          value={query}
          placeholder="Rechercher un territoire…"
          className="w-full bg-transparent text-small text-ink placeholder:text-ink-3 focus:outline-none"
          onChange={(event) => {
            setQuery(event.target.value);
            setActive(0);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 120)}
          onKeyDown={(event) => {
            if (event.key === "ArrowDown") {
              event.preventDefault();
              setActive((i) => Math.min(results.length - 1, i + 1));
            } else if (event.key === "ArrowUp") {
              event.preventDefault();
              setActive((i) => Math.max(0, i - 1));
            } else if (event.key === "Enter" && results[active]) {
              choose(results[active].territory_id);
            } else if (event.key === "Escape") {
              setOpen(false);
            }
          }}
        />
        <kbd className="hidden rounded border border-line px-1.5 text-[11px] text-ink-3 sm:inline">/</kbd>
      </div>
      {open && (
        <ul id={listId} role="listbox" className="card absolute top-full right-0 left-0 z-30 mt-1.5 max-h-72 animate-fade overflow-auto p-1">
          {results.length === 0 && <li className="px-3 py-2 text-small text-ink-3">Aucun territoire ne correspond.</li>}
          {results.map((t, index) => (
            <li
              key={t.territory_id}
              id={`${listId}-${t.territory_id}`}
              role="option"
              aria-selected={index === active}
              onMouseDown={(event) => {
                event.preventDefault();
                choose(t.territory_id);
              }}
              onMouseEnter={() => setActive(index)}
              className={cn(
                "flex cursor-pointer items-baseline justify-between gap-3 rounded-control px-3 py-2 text-small",
                index === active ? "bg-surface-3 text-ink" : "text-ink-2",
              )}
            >
              <span>{t.territory_name}</span>
              <span className="text-caption text-ink-3">{t.territory_id}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
