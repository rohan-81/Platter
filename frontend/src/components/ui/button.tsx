import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";
import type { ComponentProps } from "react";
import { twMerge } from "tailwind-merge";
const variants = cva(
  "btn inline-flex items-center justify-center gap-2 rounded-lg transition-colors disabled:opacity-50",
  {
    variants: {
      variant: { default: "primary", outline: "outline-btn", ghost: "ghost" },
    },
    defaultVariants: { variant: "default" },
  },
);
export function Button({
  asChild,
  variant,
  className,
  ...rest
}: ComponentProps<"button"> & {
  asChild?: boolean;
  variant?: "default" | "outline" | "ghost";
}) {
  const Tag = asChild ? Slot : "button";
  return (
    <Tag
      type="button"
      className={twMerge(variants({ variant }), className)}
      {...rest}
    />
  );
}
