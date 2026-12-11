import React, { useMemo, useState } from 'react';
import { Check, Copy, Plus, Search, Trash2 } from 'lucide-react';
import { GridMultiple, SavedResolution, getNearestStandardRatio } from '../utils/resolutionMath';

interface SavedPresetsViewProps {
  presets: SavedResolution[];
  currentWidth: number;
  currentHeight: number;
  currentStep: GridMultiple;
  onSaveCurrent: (name: string) => void;
  onApplyPreset: (preset: SavedResolution) => void;
  onDeletePreset: (id: string) => void;
}

export const SavedPresetsView: React.FC<SavedPresetsViewProps> = ({
  presets,
  currentWidth,
  currentHeight,
  currentStep,
  onSaveCurrent,
  onApplyPreset,
  onDeletePreset,
}) => {
  const [query, setQuery] = useState('');
  const [newName, setNewName] = useState('');
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return presets;
    return presets.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        `${p.width}x${p.height}`.includes(q) ||
        `${p.width}×${p.height}`.includes(q)
    );
  }, [presets, query]);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    const ratio = getNearestStandardRatio(currentWidth, currentHeight).label;
    onSaveCurrent(newName.trim() || `${ratio} (${currentWidth}×${currentHeight})`);
    setNewName('');
  };

  const handleCopy = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      window.setTimeout(() => setCopiedId(null), 1500);
    } catch {
      // Ignore clipboard restriction
    }
  };

  return (
    <section className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4 pb-5 border-b border-slate-200 dark:border-slate-800">
        <div>
          <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
            Saved Resolution Presets
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Stored locally in your browser for offline reuse across sessions.
          </p>
        </div>

        <form onSubmit={handleSave} className="flex items-center gap-2">
          <input
            type="text"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder={`Label for ${currentWidth}×${currentHeight}`}
            className="w-56 px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-950 text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-sky-500"
          />
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-medium rounded-lg bg-sky-600 hover:bg-sky-700 text-white transition-colors whitespace-nowrap"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Save Current (÷{currentStep})</span>
          </button>
        </form>
      </div>

      {presets.length > 0 && (
        <div className="relative max-w-sm">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter saved presets..."
            className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-sky-500"
          />
        </div>
      )}

      {presets.length === 0 ? (
        <div className="rounded-lg border border-dashed border-slate-300 dark:border-slate-700 p-10 text-center space-y-3">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
            No saved presets yet
          </h3>
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto">
            Bookmark frequently used model dimensions (like custom LoRA training buckets or storyboard frames) for instant recall.
          </p>
          <button
            type="button"
            onClick={() => onSaveCurrent(`${currentWidth}×${currentHeight} Custom`)}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-medium rounded-lg bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 hover:bg-slate-800 dark:hover:bg-white transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Save {currentWidth}×{currentHeight} Now</span>
          </button>
        </div>
      ) : filtered.length === 0 ? (
        <p className="text-sm text-slate-500 dark:text-slate-400 py-6 text-center">
          No saved presets match "{query}".
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-xs font-medium text-slate-500 dark:text-slate-400">
                <th className="py-2.5 pr-4">Preset Name</th>
                <th className="py-2.5 px-4">Dimensions</th>
                <th className="py-2.5 px-4 text-right">Megapixels</th>
                <th className="py-2.5 px-4 text-right">Step</th>
                <th className="py-2.5 pl-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80 text-sm">
              {filtered.map((item) => {
                const mp = (item.width * item.height) / 1_000_000;
                const ratio = getNearestStandardRatio(item.width, item.height).label;
                return (
                  <tr
                    key={item.id}
                    className="h-11 hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors"
                  >
                    <td className="py-2 pr-4 font-medium text-slate-900 dark:text-slate-100">
                      {item.name}
                    </td>
                    <td className="py-2 px-4 font-mono tabular-nums text-slate-700 dark:text-slate-300">
                      {item.width} × {item.height}{' '}
                      <span className="text-xs text-slate-500 dark:text-slate-400">· {ratio}</span>
                    </td>
                    <td className="py-2 px-4 text-right font-mono tabular-nums text-slate-600 dark:text-slate-400">
                      {mp.toFixed(2)} MP
                    </td>
                    <td className="py-2 px-4 text-right font-mono tabular-nums text-slate-600 dark:text-slate-400">
                      ÷{item.step}px
                    </td>
                    <td className="py-2 pl-4 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => handleCopy(item.id, `${item.width}x${item.height}`)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-mono rounded border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                        >
                          {copiedId === item.id ? (
                            <Check className="w-3 h-3 text-emerald-600" />
                          ) : (
                            <Copy className="w-3 h-3" />
                          )}
                          <span>Copy</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => onApplyPreset(item)}
                          className="px-2.5 py-1 text-xs font-medium rounded bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 hover:bg-slate-800 dark:hover:bg-white transition-colors"
                        >
                          Load
                        </button>
                        <button
                          type="button"
                          onClick={() => onDeletePreset(item.id)}
                          aria-label={`Delete ${item.name}`}
                          className="p-1.5 rounded text-slate-400 hover:text-rose-600 dark:hover:text-rose-400 transition-colors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
};
