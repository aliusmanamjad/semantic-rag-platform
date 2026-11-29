"use client";

import { Monitor, Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";
import type { ComponentType } from "react";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useMounted } from "@/hooks/use-mounted";

interface ThemeOption {
  value: "light" | "dark" | "system";
  label: string;
  icon: ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
}

const options: ThemeOption[] = [
  { value: "light", label: "Light", icon: Sun },
  { value: "dark", label: "Dark", icon: Moon },
  { value: "system", label: "System", icon: Monitor },
];

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  const mounted = useMounted();
  const active = options.find((option) => option.value === (theme ?? "system")) ?? options[2];

  if (!mounted || active === undefined) {
    return (
      <Button variant="ghost" size="icon" aria-label="Change theme" disabled>
        <Sun className="size-4" aria-hidden={true} />
      </Button>
    );
  }

  const ActiveIcon = active.icon;
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="icon" aria-label="Change theme">
          <ActiveIcon className="size-4" aria-hidden={true} />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel>Theme</DropdownMenuLabel>
        {options.map((option) => (
          <DropdownMenuCheckboxItem
            key={option.value}
            checked={theme === option.value || (option.value === "system" && theme === undefined)}
            onSelect={() => setTheme(option.value)}
          >
            <option.icon className="mr-2 size-4" aria-hidden={true} />
            {option.label}
          </DropdownMenuCheckboxItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
