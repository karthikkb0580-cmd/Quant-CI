import { useRef } from "react";

export default function ConfirmAction({
  label,
  title,
  children,
  onConfirm,
  disabled = false,
}) {
  const dialog = useRef(null);
  return (
    <>
      <button
        className="button secondary"
        disabled={disabled}
        onClick={() => dialog.current.showModal()}
      >
        {label}
      </button>
      <dialog ref={dialog} aria-label={title}>
        <h2>{title}</h2>
        <p>{children}</p>
        <div className="dialog-actions">
          <button
            className="button secondary"
            autoFocus
            onClick={() => dialog.current.close()}
          >
            Cancel
          </button>
          <button
            className="button primary"
            disabled={disabled}
            onClick={async () => {
              await onConfirm();
              dialog.current?.close();
            }}
          >
            Confirm
          </button>
        </div>
      </dialog>
    </>
  );
}
