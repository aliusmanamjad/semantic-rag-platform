"use client";

import { useId } from "react";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";

const tagline = "Lahore Development Authority - Shaping Lahore into a world-class city";

// Official LDA mark geometry (lda.gop.pk LDA-blue-logo.svg); only the paint is
// replaced with a metallic gradient.
const markPaths = [
  "M33.3906 29.582H26.9471L14.9692 50.2972H32.81C40.5029 50.2972 43.1339 41.6702 43.1339 37.243C43.15 32.0026 38.8169 29.582 33.3906 29.582ZM32.6257 43.0838H27.0993L30.8076 36.6723H33.2104C35.0726 36.6723 35.8174 37.7912 35.8174 39.0444C35.8254 40.0701 35.0085 43.0838 32.6257 43.0838Z",
  "M56.6336 29.5833H48.5843L40.7312 50.2984H48.6243L49.5214 47.9226H59.1926L62.0599 52.8832H11.5854L36.8147 9.24483L44.4235 22.3886H52.4728L40.8593 2.30745C39.3536 -0.303386 34.7242 -1.20226 32.778 2.30745C30.5073 6.4102 0 59 0 59H73.6333L56.6336 29.5833ZM51.828 41.8393L53.3618 37.7925L55.6725 41.8505L51.828 41.8393Z",
];

/**
 * Metallic LDA medallion: the official mark in a chrome gradient inside a
 * bevelled disc with a slowly rotating metal ring. The tagline is revealed as
 * a tooltip on hover or focus; rotation respects prefers-reduced-motion.
 */
export function LdaLogo({ className }: { className?: string }) {
  const gradientId = useId();
  return (
    <TooltipProvider delayDuration={150}>
      <Tooltip>
        <TooltipTrigger asChild>
          <span
            tabIndex={0}
            aria-label={tagline}
            className={cn("lda-medallion size-14 outline-offset-4", className)}
          >
            <span aria-hidden="true" className="lda-medallion-ring" />
            <span aria-hidden="true" className="lda-medallion-disc" />
            <svg
              viewBox="0 0 74 59"
              aria-hidden="true"
              className="relative h-5 w-auto drop-shadow-[0_1px_1px_rgba(0,0,0,0.45)]"
            >
              <defs>
                <linearGradient
                  id={gradientId}
                  x1="6"
                  y1="2"
                  x2="68"
                  y2="57"
                  gradientUnits="userSpaceOnUse"
                >
                  <stop offset="0" stopColor="#eaf4ff" />
                  <stop offset="0.3" stopColor="#9cc4ec" />
                  <stop offset="0.55" stopColor="#2f7cc4" />
                  <stop offset="0.78" stopColor="#0b4a83" />
                  <stop offset="1" stopColor="#7fb0dc" />
                </linearGradient>
              </defs>
              {markPaths.map((path) => (
                <path key={path} d={path} fill={`url(#${gradientId})`} />
              ))}
            </svg>
            <span aria-hidden="true" className="lda-medallion-gloss" />
          </span>
        </TooltipTrigger>
        <TooltipContent
          side="right"
          className="max-w-60 rounded-full border-0 bg-linear-to-r from-brand/90 to-brand-accent/90 px-4 py-2 text-xs font-medium text-brand-foreground shadow-lg shadow-brand/30 backdrop-blur-md"
        >
          {tagline}
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
