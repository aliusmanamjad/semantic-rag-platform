import { Badge, type BadgeProps } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { DocumentVersion, PageExtraction, ProcessingJob } from "@/lib/api/types";

type Variant = NonNullable<BadgeProps["variant"]>;

const jobVariants: Record<ProcessingJob["status"], Variant> = {
  PENDING: "outline",
  RUNNING: "secondary",
  SUCCEEDED: "success",
  FAILED: "destructive",
};

const extractionVariants: Record<PageExtraction["class"], Variant> = {
  NATIVE: "success",
  OCR_REQUIRED: "warning",
  UNCERTAIN: "warning",
  FAILED: "destructive",
};

export function VersionTable({ versions }: { versions: DocumentVersion[] }) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Version</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Pages</TableHead>
          <TableHead>SHA-256</TableHead>
          <TableHead>Created</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {versions.map((version) => (
          <TableRow key={version.id}>
            <TableCell className="font-medium">v{version.version_no}</TableCell>
            <TableCell>{version.status}</TableCell>
            <TableCell className="tabular-nums">{version.page_count ?? "—"}</TableCell>
            <TableCell className="max-w-64 truncate font-mono text-xs">
              {version.sha256 ?? "—"}
            </TableCell>
            <TableCell className="text-muted-foreground">
              {new Date(version.created_at).toLocaleString()}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

export function JobTable({ jobs }: { jobs: ProcessingJob[] }) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Step</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Attempt</TableHead>
          <TableHead>Error</TableHead>
          <TableHead>Finished</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {jobs.map((job) => (
          <TableRow key={job.id}>
            <TableCell className="font-medium">{job.step}</TableCell>
            <TableCell>
              <Badge variant={jobVariants[job.status]}>{job.status}</Badge>
            </TableCell>
            <TableCell className="tabular-nums">{job.attempt}</TableCell>
            <TableCell className="text-destructive">{job.error_code ?? "—"}</TableCell>
            <TableCell className="text-muted-foreground">
              {job.finished_at === undefined || job.finished_at === null
                ? "In progress"
                : new Date(job.finished_at).toLocaleString()}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

export function ExtractionTable({ pages }: { pages: PageExtraction[] }) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Page</TableHead>
          <TableHead>Class</TableHead>
          <TableHead>Method</TableHead>
          <TableHead>Characters</TableHead>
          <TableHead>OCR</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {pages.map((page) => (
          <TableRow key={page.page_no}>
            <TableCell className="tabular-nums">{page.page_no}</TableCell>
            <TableCell>
              <Badge variant={extractionVariants[page.class]}>{page.class}</Badge>
            </TableCell>
            <TableCell>{page.method}</TableCell>
            <TableCell className="tabular-nums">{page.char_count ?? "—"}</TableCell>
            <TableCell className="text-muted-foreground">{page.ocr_engine ?? "—"}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
