# ADR 0005 — React + Vite + Tailwind v4, hand-rolled primitives
Status: accepted · 2026-12-02

The spec suggests shadcn/ui. The MVP needs about 6 primitives (Card, Button, Badge, Field, Empty, ErrorNote), written in `src/components/ui.tsx` in about 100 lines on top of the palette tokens. The shadcn generator and Radix packages would add more code than they save at this size. Adopt shadcn when complex primitives are needed (combobox, date picker, command palette).
Routing is hash-based with no router dependency, because there are 8 pages. The built frontend is served by FastAPI, so there is one process and one port.
