"use client";

import { Brain, Cpu } from "lucide-react";
import { useState } from "react";
import { ErrorState, LoadingState } from "@/components/layout/states";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useKnowledgeBases } from "@/features/knowledge-bases/use-knowledge-bases";
import type { LlmModel } from "@/lib/api/types";
import { LlmModelDialog } from "./llm-model-dialog";
import { llmRoles, type LlmModelFormValues } from "./schemas";
import { useLlmModels } from "./use-llm-models";

const ALL_KBS = "all";

export function LlmModelManager() {
  const registry = useLlmModels();
  const knowledgeBases = useKnowledgeBases();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editing, setEditing] = useState<LlmModel | null>(null);
  const [assignModel, setAssignModel] = useState("");
  const [assignRole, setAssignRole] = useState("user");
  const [assignKb, setAssignKb] = useState(ALL_KBS);
  const [actionError, setActionError] = useState<string | null>(null);

  if (registry.isLoading) return <LoadingState label="Loading language models…" />;
  if (registry.error !== null) {
    return (
      <ErrorState description={registry.error}>
        <Button onClick={() => void registry.refresh()}>Retry</Button>
      </ErrorState>
    );
  }

  const save = async (values: LlmModelFormValues) => {
    setActionError(null);
    const shared = {
      label: values.label,
      kind: values.kind,
      model: values.model,
      base_url: values.base_url?.trim() ? values.base_url.trim() : undefined,
      api_key: values.api_key?.trim() ? values.api_key.trim() : undefined,
    };
    if (editing !== null) {
      await registry.update(editing.id, shared);
    } else {
      await registry.create(shared);
    }
  };

  const assign = async () => {
    if (assignModel === "") return;
    setActionError(null);
    try {
      await registry.assign({
        llm_model_id: assignModel,
        role: assignRole as (typeof llmRoles)[number]["value"],
        kb_id: assignKb === ALL_KBS ? null : assignKb,
      });
    } catch {
      setActionError("The assignment could not be saved.");
    }
  };

  const kbName = (kbId: string | null | undefined) =>
    kbId === null || kbId === undefined
      ? "All knowledge bases"
      : (knowledgeBases.items.find((item) => item.id === kbId)?.name ?? kbId);
  const modelName = (modelId: string) =>
    registry.models.find((item) => item.id === modelId)?.label ?? modelId;

  return (
    <div className="space-y-6">
      <section>
        <h2 className="text-xl font-semibold tracking-tight">Language models</h2>
        <p className="text-sm text-muted-foreground">
          Register local or cloud OpenAI-compatible endpoints and bind them to user roles and
          knowledge bases. Unassigned combinations keep using the environment-configured model.
        </p>
      </section>

      {(actionError !== null || registry.message !== null) && (
        <p
          role="alert"
          className="rounded-md border border-destructive px-3 py-2 text-sm text-destructive"
        >
          {actionError ?? registry.message}
        </p>
      )}

      <Card>
        <CardHeader className="flex-row items-start justify-between gap-3">
          <div className="space-y-1">
            <CardTitle className="text-base">Registered models</CardTitle>
            <CardDescription className="text-xs">
              The API key is write-only: the list only shows whether one is stored.
            </CardDescription>
          </div>
          <Button
            type="button"
            size="sm"
            onClick={() => {
              setEditing(null);
              setDialogOpen(true);
            }}
          >
            Add model
          </Button>
        </CardHeader>
        <CardContent>
          {registry.models.length === 0 ? (
            <p className="text-sm text-muted-foreground">No language models registered yet.</p>
          ) : (
            <ul className="divide-y rounded-md border">
              {registry.models.map((item) => (
                <li key={item.id} className="flex flex-wrap items-center gap-3 px-3 py-2">
                  <span className="flex min-w-0 flex-1 items-center gap-2">
                    {item.kind === "local" ? (
                      <Cpu className="size-4 text-muted-foreground" aria-hidden="true" />
                    ) : (
                      <Brain className="size-4 text-muted-foreground" aria-hidden="true" />
                    )}
                    <span className="min-w-0">
                      <span className="block truncate text-sm font-medium">{item.label}</span>
                      <span className="block truncate text-xs text-muted-foreground">
                        {item.model} · {item.base_url}
                      </span>
                    </span>
                  </span>
                  <Badge variant={item.kind === "local" ? "secondary" : "outline"}>
                    {item.kind}
                  </Badge>
                  {item.has_api_key && <Badge variant="outline">key stored</Badge>}
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setEditing(item);
                      setDialogOpen(true);
                    }}
                  >
                    Edit
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={registry.mutating}
                    onClick={() => void registry.remove(item.id)}
                  >
                    Delete
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Assignments</CardTitle>
          <CardDescription className="text-xs">
            A knowledge-base assignment wins over the role default when the retrieved evidence comes
            from that knowledge base. Several models may serve the same role or KB: exactly one is
            Active and answers; the others are Shadowed and can be activated with one click.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,1.5fr)_auto] sm:items-end">
            <div className="space-y-2">
              <Label>Model</Label>
              <Select value={assignModel} onValueChange={setAssignModel}>
                <SelectTrigger aria-label="Model">
                  <SelectValue placeholder="Choose a model" />
                </SelectTrigger>
                <SelectContent>
                  {registry.models.map((item) => (
                    <SelectItem key={item.id} value={item.id}>
                      {item.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Role</Label>
              <Select value={assignRole} onValueChange={setAssignRole}>
                <SelectTrigger aria-label="Role">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {llmRoles.map((role) => (
                    <SelectItem key={role.value} value={role.value}>
                      {role.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Knowledge base</Label>
              <Select value={assignKb} onValueChange={setAssignKb}>
                <SelectTrigger aria-label="Knowledge base">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={ALL_KBS}>All knowledge bases</SelectItem>
                  {knowledgeBases.items.map((item) => (
                    <SelectItem key={item.id} value={item.id}>
                      {item.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <Button
              type="button"
              disabled={assignModel === "" || registry.mutating}
              onClick={() => void assign()}
            >
              Assign
            </Button>
          </div>

          {registry.assignments.length === 0 ? (
            <p className="text-sm text-muted-foreground">No assignments yet.</p>
          ) : (
            <ul className="divide-y rounded-md border">
              {registry.assignments.map((item) => (
                <li key={item.id} className="flex flex-wrap items-center gap-3 px-3 py-2 text-sm">
                  <Badge variant="secondary">
                    {llmRoles.find((role) => role.value === item.role)?.label ?? item.role}
                  </Badge>
                  <span className="min-w-0 flex-1 truncate">{kbName(item.kb_id)}</span>
                  <span className="truncate text-muted-foreground">
                    {modelName(item.llm_model_id)}
                  </span>
                  {item.is_active ? (
                    <Button
                      type="button"
                      size="sm"
                      variant="secondary"
                      aria-pressed
                      title="Click to shadow this assignment"
                      disabled={registry.mutating}
                      onClick={() => void registry.setActive(item.id, false)}
                    >
                      Active
                    </Button>
                  ) : (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      aria-pressed={false}
                      title="Click to make this assignment active"
                      disabled={registry.mutating}
                      onClick={() => void registry.setActive(item.id, true)}
                    >
                      Shadowed
                    </Button>
                  )}
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={registry.mutating}
                    onClick={() => void registry.unassign(item.id)}
                  >
                    Remove
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <LlmModelDialog
        key={editing?.id ?? "new"}
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        initial={editing ?? undefined}
        onSave={save}
      />
    </div>
  );
}
