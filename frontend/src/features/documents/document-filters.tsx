"use client";

import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { KnowledgeBase } from "@/lib/api/types";
import type { DocumentFilters } from "./use-documents";
import { documentStatuses } from "./status";

interface Props {
  knowledgeBases: KnowledgeBase[];
  filters: DocumentFilters;
  onChange: (filters: DocumentFilters) => void;
}

export function DocumentFiltersBar({ knowledgeBases, filters, onChange }: Props) {
  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <div className="space-y-2">
        <Label htmlFor="document-kb-filter">Knowledge base</Label>
        <Select
          value={filters.kb_id ?? "all"}
          onValueChange={(value) =>
            onChange({ ...filters, kb_id: value === "all" ? undefined : value })
          }
        >
          <SelectTrigger id="document-kb-filter">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All knowledge bases</SelectItem>
            {knowledgeBases.map((item) => (
              <SelectItem key={item.id} value={item.id}>
                {item.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="space-y-2">
        <Label htmlFor="document-status-filter">Status</Label>
        <Select
          value={filters.status ?? "all"}
          onValueChange={(value) =>
            onChange({
              ...filters,
              status: value === "all" ? undefined : (value as DocumentFilters["status"]),
            })
          }
        >
          <SelectTrigger id="document-status-filter">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            {documentStatuses.map((status) => (
              <SelectItem key={status} value={status}>
                {status.replaceAll("_", " ")}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="space-y-2">
        <Label htmlFor="document-archive-filter">Archive view</Label>
        <Select
          value={filters.include_archived === true ? "include" : "exclude"}
          onValueChange={(value) => onChange({ ...filters, include_archived: value === "include" })}
        >
          <SelectTrigger id="document-archive-filter">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="exclude">Active documents</SelectItem>
            <SelectItem value="include">Include archived</SelectItem>
          </SelectContent>
        </Select>
      </div>
    </div>
  );
}
