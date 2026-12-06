import * as React from "react"
import { cn } from "@/lib/utils"

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "default" | "outline" | "ghost" | "destructive" | "terminal-primary" | "terminal-secondary" | "terminal-danger"
  size?: "sm" | "md" | "lg"
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "default", size = "md", ...props }, ref) => {
    const base =
      "inline-flex items-center justify-center rounded-md font-medium transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none"

    const variants = {
      default: "bg-[var(--terminal-orange)] text-white hover:bg-[var(--terminal-orange-hover)] focus:ring-[var(--terminal-orange)] shadow-sm hover:shadow-md",
      outline: "border border-[var(--terminal-gray-300)] text-[var(--terminal-gray-700)] bg-[var(--card)] hover:bg-[var(--terminal-gray-50)] hover:border-[var(--terminal-gray-400)] focus:ring-[var(--terminal-gray-400)]",
      ghost: "hover:bg-[var(--terminal-gray-100)] text-[var(--terminal-gray-700)] focus:ring-[var(--terminal-gray-400)]",
      destructive: "bg-[var(--terminal-red)] text-white hover:bg-[#B71C1C] focus:ring-[var(--terminal-red)] shadow-sm hover:shadow-md",
      "terminal-primary": "bg-[var(--terminal-orange)] text-white hover:bg-[var(--terminal-orange-hover)] focus:ring-[var(--terminal-orange)] shadow-sm hover:shadow-md",
      "terminal-secondary": "bg-[var(--card)] text-[var(--terminal-gray-700)] border border-[var(--terminal-gray-300)] hover:bg-[var(--terminal-gray-50)] hover:border-[var(--terminal-gray-400)] focus:ring-[var(--terminal-gray-400)]",
      "terminal-danger": "bg-[var(--terminal-red)] text-white hover:bg-[#B71C1C] focus:ring-[var(--terminal-red)] shadow-sm hover:shadow-md"
    }

    const sizes = {
      sm: "px-3 py-1.5 text-sm",
      md: "px-4 py-2 text-sm",
      lg: "px-6 py-3 text-base",
    }

    return (
      <button
        ref={ref}
        className={cn(base, variants[variant], sizes[size], className)}
        {...props}
      />
    )
  }
)

Button.displayName = "Button"
