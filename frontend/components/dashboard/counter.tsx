"use client";

import * as React from "react";

interface CounterProps {
  value: number;
  duration?: number;
  format?: (n: number) => string;
}

export function Counter({ value, duration = 800, format = (n) => n.toLocaleString() }: CounterProps) {
  const [display, setDisplay] = React.useState(0);
  const startRef = React.useRef<number | null>(null);

  React.useEffect(() => {
    let raf = 0;
    const animate = (ts: number) => {
      if (startRef.current === null) startRef.current = ts;
      const elapsed = ts - startRef.current;
      const t = Math.min(1, elapsed / duration);
      // easeOutCubic
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay(value * eased);
      if (t < 1) raf = requestAnimationFrame(animate);
    };
    raf = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(raf);
  }, [value, duration]);

  return <span>{format(display)}</span>;
}
