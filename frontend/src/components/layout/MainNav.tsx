import { NavLink } from "react-router";

import { cn } from "../../lib/cn";

const ITEMS = [
  { to: "/", label: "Vue d'ensemble", end: true },
  { to: "/territoires", label: "Territoires", end: false },
  { to: "/comparer", label: "Comparer", end: false },
  { to: "/recommandations", label: "Recommandations", end: false },
  { to: "/methodologie", label: "Méthodologie", end: false },
];

export function MainNav() {
  return (
    <nav aria-label="Navigation principale" className="-mb-px overflow-x-auto">
      <ul className="flex min-w-max gap-1">
        {ITEMS.map((item) => (
          <li key={item.to}>
            <NavLink
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                cn(
                  "block border-b-2 px-3 py-3 text-small font-medium",
                  isActive ? "border-pulse text-ink" : "border-transparent text-ink-2 hover:border-line-strong hover:text-ink",
                )
              }
            >
              {item.label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}
