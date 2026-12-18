import { Trash2, ShieldAlert, ShieldCheck } from "lucide-react";
import { Checkbox } from "@/components/ui/checkbox";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog";

const actionBtn = "inline-flex items-center gap-1.5 px-2.5 py-1.5 text-[11px] uppercase font-bold tracking-wide border whitespace-nowrap transition-colors";

const iconBtn = "inline-flex items-center justify-center w-8 h-8 border transition-colors";

export const RowActions = ({ id, onDelete, onSpam, spamLabel = "Spam" }) => (
  <div className="flex items-center gap-1.5 justify-end">
    {onSpam && (
      <button
        onClick={onSpam}
        title={spamLabel === "Spam" ? "Mark as spam" : "Not spam - move back"}
        aria-label={spamLabel === "Spam" ? "Mark as spam" : "Not spam"}
        className={spamLabel === "Spam"
          ? `${iconBtn} border-ink/15 text-ink/50 hover:border-amber-500 hover:text-amber-700`
          : `${iconBtn} border-emerald-300 text-emerald-600 hover:bg-emerald-600 hover:border-emerald-600 hover:text-white`}
        data-testid={`spam-row-${id}`}
      >
        {spamLabel === "Spam" ? <ShieldAlert className="w-4 h-4" /> : <ShieldCheck className="w-4 h-4" />}
      </button>
    )}
    <button
      onClick={onDelete}
      title="Delete"
      aria-label="Delete"
      className={`${iconBtn} border-rose-200 text-rose-600 hover:bg-rose-600 hover:border-rose-600 hover:text-white`}
      data-testid={`delete-row-${id}`}
    >
      <Trash2 className="w-4 h-4" />
    </button>
  </div>
);

export const BulkBar = ({ count, onDelete, onSpam, spamLabel, onClear }) =>
  count > 0 && (
    <div className="flex flex-wrap items-center gap-3 mb-4 border border-ink/15 bg-white px-4 py-3" data-testid="bulk-bar">
      <span className="text-ink text-sm font-bold" data-testid="bulk-count">{count} selected</span>
      <button onClick={onDelete} className={`${actionBtn} bg-rose-600 border-rose-600 text-white hover:bg-rose-700`} data-testid="bulk-delete">
        <Trash2 className="w-3.5 h-3.5" /> Delete selected
      </button>
      {onSpam && (
        <button onClick={onSpam} className={`${actionBtn} border-ink/20 text-ink/70 hover:border-amber-500 hover:text-amber-700`} data-testid="bulk-spam">
          {spamLabel}
        </button>
      )}
      <button onClick={onClear} className="text-ink/50 hover:text-ink text-xs uppercase font-bold tracking-wide ml-auto" data-testid="bulk-clear">
        Clear selection
      </button>
    </div>
  );

export const ConfirmDialog = ({ confirm, onClose }) => (
  <AlertDialog open={!!confirm} onOpenChange={(o) => !o && onClose()}>
    <AlertDialogContent className="bg-white border-ink/10">
      <AlertDialogHeader>
        <AlertDialogTitle className="text-ink">{confirm?.title}</AlertDialogTitle>
        <AlertDialogDescription className="text-ink/60">{confirm?.description}</AlertDialogDescription>
      </AlertDialogHeader>
      <AlertDialogFooter>
        <AlertDialogCancel className="rounded-none text-ink border-ink/20" data-testid="confirm-cancel">Cancel</AlertDialogCancel>
        <AlertDialogAction
          onClick={() => confirm?.onConfirm()}
          className="rounded-none bg-rose-600 hover:bg-rose-700 text-white"
          data-testid="confirm-ok"
        >
          {confirm?.cta || "Delete"}
        </AlertDialogAction>
      </AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
);

export const SelectableTable = ({ headers, rows, testid, empty, selected, onToggle, onToggleAll }) => {
  const allOn = rows.length > 0 && rows.every((r) => selected.has(r.id));
  return (
    <div className="border border-ink/10 bg-white overflow-x-auto" data-testid={testid}>
      {rows.length === 0 ? (
        <div className="p-10 text-center text-ink/50">{empty}</div>
      ) : (
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-ink/5 text-left">
              <th className="pl-4 py-3 w-8">
                <Checkbox
                  checked={allOn}
                  onCheckedChange={() => onToggleAll(rows.map((r) => r.id), !allOn)}
                  aria-label="Select all"
                  className="border-ink/40 data-[state=checked]:bg-ink data-[state=checked]:text-white"
                  data-testid={`${testid}-select-all`}
                />
              </th>
              {headers.map((h, i) => (
                <th key={`${h}-${i}`} className="px-4 py-3 text-ink/50 uppercase text-xs tracking-wide font-bold whitespace-nowrap">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className={`border-t border-ink/10 text-ink/80 align-top ${selected.has(r.id) ? "bg-lime/10" : ""}`}>
                <td className="pl-4 py-3">
                  <Checkbox
                    checked={selected.has(r.id)}
                    onCheckedChange={() => onToggle(r.id)}
                    aria-label="Select row"
                    className="border-ink/40 data-[state=checked]:bg-ink data-[state=checked]:text-white"
                    data-testid={`select-row-${r.id}`}
                  />
                </td>
                {r.cells.map((cell, j) => <td key={j} className={`px-4 py-3 ${j === r.cells.length - 1 ? "pr-4 pl-2 w-px" : ""}`}>{cell}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
};
