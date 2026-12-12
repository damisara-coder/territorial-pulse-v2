import { NavLink } from "react-router";

import { useGlobalSelection } from "../../context/GlobalSelection";
import { cn } from "../../lib/cn";
import { Icon, type IconName } from "../ui/Icon";
import { BrandMark } from "./BrandMark";

const ITEMS: Array<{ to: string; label: string; icon: IconName; end?: boolean; hint: string }> = [
  { to: "/", label: "Carte territoriale", icon: "map", end: true, hint: "Vue d'ensemble" },
  { to: "/analyses", label: "Explorer", icon: "explore", hint: "Classement, heatmap, nuage de points" },
  { to: "/comparer", label: "Studio de comparaison", icon: "compare", hint: "2 ou 3 territoires" },
  { to: "/crash-test", label: "Crash Test géopolitique", icon: "stress", hint: "Scénarios de choc, vulnérabilités, résilience" },
  { to: "/luminosite", label: "Luminosité nocturne", icon: "moon", hint: "Radiance satellite VIIRS par province" },
  { to: "/decisions", label: "Centre de décision", icon: "decision", hint: "Forces, fiabilité, priorités" },
  { to: "/territoires", label: "Fiches territoires", icon: "territory", hint: "Indicateurs et sources" },
  { to: "/methodologie", label: "Méthodologie", icon: "method", hint: "Calcul et limites" },
];

interface SidebarProps {
  collapsed: boolean;
  onToggle: () => void;
  /** Fermeture du tiroir sur mobile après navigation. */
  onNavigate?: () => void;
}

/** Navigation principale. Les liens conservent les filtres globaux (territoire en focus, profil). */
export function Sidebar({ collapsed, onToggle, onNavigate }: SidebarProps) {
  const { withGlobals } = useGlobalSelection();
  return (
    <div className="flex h-full flex-col">
      <div className={cn("flex h-16 items-center px-4", collapsed && "justify-center px-0")}>
        <BrandMark compact={collapsed} />
      </div>
      <nav aria-label="Navigation principale" className="flex-1 px-3 py-2">
        <ul className="flex flex-col gap-1">
          {ITEMS.map((item) => (
            <li key={item.to}>
              <NavLink
                to={withGlobals(item.to)}
                end={item.end}
                onClick={onNavigate}
                title={collapsed ? `${item.label} — ${item.hint}` : item.hint}
                className={({ isActive }) =>
                  cn(
                    "group relative flex items-center gap-3 rounded-control px-3 py-2.5 text-small font-medium transition-colors duration-150",
                    collapsed && "justify-center px-0",
                    isActive
                      ? "bg-pulse-wash text-ink shadow-[inset_3px_0_0_var(--color-pulse-strong)]"
                      : "text-ink-2 hover:bg-surface-2 hover:text-ink",
                  )
                }
              >
                <Icon name={item.icon} className="size-5 shrink-0" />
                <span className={cn(collapsed && "sr-only")}>{item.label}</span>
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <button
        type="button"
        onClick={onToggle}
        className="m-3 hidden items-center justify-center gap-2 rounded-control border border-line px-3 py-2 text-caption text-ink-3 transition-colors hover:border-line-strong hover:text-ink lg:flex"
        aria-label={collapsed ? "Déplier la navigation" : "Replier la navigation"}
      >
        <Icon name={collapsed ? "expand" : "collapse"} />
        {!collapsed && "Replier"}
      </button>
    </div>
  );
}
