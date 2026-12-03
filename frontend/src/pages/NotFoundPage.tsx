import { Link } from "react-router";

import { PageHeader } from "../components/layout/PageHeader";
import { EmptyState } from "../components/states/EmptyState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

export function NotFoundPage() {
  useDocumentTitle("Page introuvable");
  return (
    <>
      <PageHeader title="Page introuvable" />
      <EmptyState
        title="Cette adresse ne correspond à aucune page."
        message="Le lien est peut-être incomplet ou ancien."
        action={
          <Link to="/" className="text-small font-medium text-pulse-strong hover:underline">
            Revenir à la vue d'ensemble
          </Link>
        }
      />
    </>
  );
}
