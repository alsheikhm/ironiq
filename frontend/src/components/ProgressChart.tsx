import {
  AreaChart,
  Area,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { WorkoutSession } from "../types/session";
export default function ProgressChart({
  sessions,
  exercise,
  volume,
}: {
  sessions: WorkoutSession[];
  exercise: string;
  volume: boolean;
}) {
  const data = [...sessions].reverse().flatMap((s) => {
    const sets = s.exercises
      .filter((e) => e.exercise.trim().toLowerCase() === exercise.trim().toLowerCase())
      .flatMap((e) => e.sets);
    if (!sets.length) return [];
    return [
      {
        date: new Date(s.workout_date + "T12:00:00").toLocaleDateString(
          "en-US",
          { month: "short", day: "numeric", year: "2-digit" },
        ),
        value: volume
          ? sets.reduce((n, set) => n + set.training_volume, 0)
          : Math.max(...sets.map((x) => x.estimated_1rm)),
      },
    ];
  });
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart
          data={data}
          margin={{ top: 16, right: 20, left: 0, bottom: 0 }}
        >
          <defs>
            <linearGradient id="wash" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor="#94d559" stopOpacity=".5" />
              <stop offset="100%" stopColor="#94d559" stopOpacity=".03" />
            </linearGradient>
          </defs>
          <CartesianGrid
            vertical={false}
            stroke="#e4e8de"
            strokeDasharray="4 4"
          />
          <XAxis
            dataKey="date"
            axisLine={false}
            tickLine={false}
            tickMargin={10}
            minTickGap={22}
          />
          <YAxis domain={["auto", "auto"]} axisLine={false} tickLine={false} />
          <Tooltip />
          <Area
            dataKey="value"
            unit=" lb"
            name={volume ? "Volume" : "Est. 1RM"}
            type="linear"
            stroke="#176349"
            strokeWidth={3}
            fill="url(#wash)"
            dot={{ r: 3, fill: "#176349" }}
            isAnimationActive={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
