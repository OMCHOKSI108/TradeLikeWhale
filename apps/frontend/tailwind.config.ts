import type { Config } from "tailwindcss";

export default {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // AWS Color Palette
        aws: {
          orange: "#FF9900",
          "orange-hover": "#E77E00",
          "dark-blue": "#161E2D",
          "light-blue": "#146EB4",
          gray: {
            50: "#F9F9F9",
            100: "#F1F3F4",
            200: "#E3E6E8",
            300: "#C7CDD0",
            400: "#9AA3A8",
            500: "#737D82",
            600: "#545B61",
            700: "#3B4348",
            800: "#232F3E",
            900: "#161E2D",
          },
          red: "#D13212",
          green: "#1D8102",
          yellow: "#F2B822",
        },
        // Semantic colors using AWS palette
        background: "var(--background)",
        foreground: "var(--foreground)",
        card: "var(--card)",
        border: "var(--border)",
        primary: "var(--primary)",
        "primary-foreground": "var(--primary-foreground)",
        secondary: "var(--secondary)",
        "secondary-foreground": "var(--secondary-foreground)",
        muted: "var(--muted)",
        "muted-foreground": "var(--muted-foreground)",
        accent: "var(--accent)",
        "accent-foreground": "var(--accent-foreground)",
        destructive: "var(--destructive)",
        "destructive-foreground": "var(--destructive-foreground)",
        success: "var(--success)",
        "success-foreground": "var(--success-foreground)",
        warning: "var(--warning)",
        "warning-foreground": "var(--warning-foreground)",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "Inter", "sans-serif"],
      },
    },
  },
  plugins: [],
} satisfies Config;
