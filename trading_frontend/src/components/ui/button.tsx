import * as React from "react"
import { cn } from "@/lib/utils"

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "default" | "outline" | "ghost" | "destructive" | "aws-primary" | "aws-secondary" | "aws-danger"
  size?: "sm" | "md" | "lg"
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "default", size = "md", ...props }, ref) => {
    const base =
      "inline-flex items-center justify-center rounded-md font-medium transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none"

    const variants = {
      default: "bg-[var(--aws-orange)] text-white hover:bg-[var(--aws-orange-hover)] focus:ring-[var(--aws-orange)] shadow-sm hover:shadow-md",
      outline: "border border-[var(--aws-gray-300)] text-[var(--aws-gray-700)] bg-white hover:bg-[var(--aws-gray-50)] hover:border-[var(--aws-gray-400)] focus:ring-[var(--aws-gray-400)]",
      ghost: "hover:bg-[var(--aws-gray-100)] text-[var(--aws-gray-700)] focus:ring-[var(--aws-gray-400)]",
      destructive: "bg-[var(--aws-red)] text-white hover:bg-[#B71C1C] focus:ring-[var(--aws-red)] shadow-sm hover:shadow-md",
      "aws-primary": "bg-[var(--aws-orange)] text-white hover:bg-[var(--aws-orange-hover)] focus:ring-[var(--aws-orange)] shadow-sm hover:shadow-md",
      "aws-secondary": "bg-white text-[var(--aws-gray-700)] border border-[var(--aws-gray-300)] hover:bg-[var(--aws-gray-50)] hover:border-[var(--aws-gray-400)] focus:ring-[var(--aws-gray-400)]",
      "aws-danger": "bg-[var(--aws-red)] text-white hover:bg-[#B71C1C] focus:ring-[var(--aws-red)] shadow-sm hover:shadow-md"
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
