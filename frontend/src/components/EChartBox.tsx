import { useEffect, useRef, useState } from "react";
import * as echarts from "echarts/core";
import { BarChart, LineChart, PieChart } from "echarts/charts";
import { GridComponent, TooltipComponent } from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import type { EChartsCoreOption } from "echarts/core";

echarts.use([BarChart, LineChart, PieChart, GridComponent, TooltipComponent, CanvasRenderer]);

interface EChartBoxProps {
  option: EChartsCoreOption;
  height?: number;
}

export function EChartBox({ option, height = 260 }: EChartBoxProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);
  const [isNarrow, setIsNarrow] = useState<boolean>(() =>
    typeof window !== "undefined" ? window.innerWidth < 520 : false
  );

  useEffect(() => {
    if (!containerRef.current) return;
    const instance = echarts.init(containerRef.current, undefined, { renderer: "canvas" });
    chartRef.current = instance;

    const observer = new ResizeObserver((entries) => {
      const width = entries[0]?.contentRect.width ?? 400;
      setIsNarrow(width < 420);
      instance.resize();
    });
    observer.observe(containerRef.current);

    return () => {
      observer.disconnect();
      instance.dispose();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!chartRef.current) return;
    const rawGrid = (option.grid as Record<string, unknown> | undefined) || undefined;
    const adaptedOption: EChartsCoreOption =
      isNarrow && rawGrid
        ? {
            ...option,
            grid: {
              ...rawGrid,
              left: typeof rawGrid.left === "number" && rawGrid.left > 95 ? 95 : rawGrid.left,
              right: 12,
            },
          }
        : option;

    chartRef.current.setOption(adaptedOption, true);
  }, [option, isNarrow]);

  return (
    <div
      ref={containerRef}
      style={{ width: "100%", height: isNarrow ? Math.min(height, 230) : height, touchAction: "pan-y" }}
    />
  );
}
