import React, { useMemo, useState } from 'react';
import { Check, Copy } from 'lucide-react';
import { GridMultiple, buildScaleMatrix } from '../utils/resolutionMath';

interface ScaleMatrixViewProps {
  width: number;
  height: number;
  step: GridMultiple;
  onApplyDimensions: (width: number, height: number) => void;
}

type MatrixFilter = 'all' | 'scale' | 'megapixel';

export const ScaleMatrixView: React.FC<ScaleMatrixViewProps> = ({
  width,
  height,
  step,
  onApplyDimensions,
}) => {
  const [filter, setFilter] = useState<MatrixFilter>('all');
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const rows = useMemo(() => buildScaleMatrix(width, height, step), [width, height, step]);

  const visibleRows = useMemo(
    () => (filter === 'all' ? rows : rows.filter((r) => r.kind === filter)),
    [rows, filter]
  );

  const handleCopyRow = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      window.setTimeout(() => setCopiedId(null), 1500);
    } catch {
      // Ignore clipboard failure
    }
  };

  return (
    <section className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-5 border-b border-slate-200 dark:border-slate-800">
        <div>
          <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
            Scale & Megapixel Ladder
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Aligned multiples of {step}px derived from base frame {width} × {height} px.
          </p>
        </div>

        <div className="flex items-center gap-1 p-1 bg-slate-100 dark:bg-slate-800 rounded-lg">
          {(
            [
              { id: 'all', label: 'All Tiers' },
              { id: 'scale', label: 'Scale Multipliers' },
              { id: 'megapixel', label: 'Megapixel Budgets' },
            ] as { id: MatrixFilter; label: string }[]
          ).map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setFilter(tab.id)}
              className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap ${
                filter === tab.id
                  ? 'bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 shadow-sm'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto mt-4">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-slate-200 dark:border-slate-800 text-xs font-medium text-slate-500 dark:text-slate-400">
              <th className="py-2.5 pr-4">Tier</th>
              <th className="py-2.5 px-4">Dimensions (px)</th>
              <th className="py-2.5 px-4 text-right">Megapixels</th>
              <th className="py-2.5 px-4">Latent Grid (÷8)</th>
              <th className="py-2.5 px-4 text-right">Ratio Drift</th>
              <th className="py-2.5 px-4 text-right">RGBA Buffer</th>
              <th className="py-2.5 pl-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80 text-sm">
            {visibleRows.map((row) => {
              const isCurrent = row.width === width && row.height === height;
              return (
                <tr
                  key={row.id}
                  className={`h-11 transition-colors ${
                    isCurrent
                      ? 'bg-sky-50/60 dark:bg-sky-950/30'
                      : 'hover:bg-slate-50 dark:hover:bg-slate-800/40'
                  }`}
                >
                  <td className="py-2 pr-4 font-medium text-slate-800 dark:text-slate-200 whitespace-nowrap">
                    {row.label}
                  </td>
                  <td className="py-2 px-4 font-mono font-semibold tabular-nums text-slate-900 dark:text-slate-100 whitespace-nowrap">
                    {row.width} × {row.height}
                  </td>
                  <td className="py-2 px-4 text-right font-mono tabular-nums text-slate-700 dark:text-slate-300">
                    {row.megapixels.toFixed(2)} MP
                  </td>
                  <td className="py-2 px-4 font-mono tabular-nums text-slate-600 dark:text-slate-400 whitespace-nowrap">
                    {row.latentGrid}
                  </td>
                  <td className="py-2 px-4 text-right font-mono tabular-nums text-slate-600 dark:text-slate-400">
                    {row.aspectDeltaPct < 0.05 ? 'Exact' : `${row.aspectDeltaPct.toFixed(2)}%`}
                  </td>
                  <td className="py-2 px-4 text-right font-mono tabular-nums text-slate-600 dark:text-slate-400">
                    {row.vramMb.toFixed(1)} MB
                  </td>
                  <td className="py-2 pl-4 text-right whitespace-nowrap">
                    <div className="inline-flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => handleCopyRow(row.id, `${row.width}x${row.height}`)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-mono rounded border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                      >
                        {copiedId === row.id ? (
                          <Check className="w-3 h-3 text-emerald-600" />
                        ) : (
                          <Copy className="w-3 h-3" />
                        )}
                        <span>Copy</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => onApplyDimensions(row.width, row.height)}
                        disabled={isCurrent}
                        className="px-2.5 py-1 text-xs font-medium rounded bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 hover:bg-slate-800 dark:hover:bg-white disabled:opacity-40 transition-colors"
                      >
                        {isCurrent ? 'Active' : 'Apply'}
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
};
