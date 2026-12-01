"use client";

import { useState } from "react";
import { useLang } from "@/i18n";

export default function LoginPage() {
  const { t } = useLang();
  const [note, setNote] = useState(false);

  return (
    <form
      className="mx-auto flex max-w-sm flex-col gap-4 py-16"
      onSubmit={(e) => {
        e.preventDefault();
        setNote(true);
      }}
    >
      <h1 className="text-2xl font-bold">{t("nav.login")}</h1>
      <label className="flex flex-col gap-1">
        {t("auth.email")}
        <input type="email" required className="rounded border p-2" autoComplete="email" />
      </label>
      <label className="flex flex-col gap-1">
        {t("auth.password")}
        <input
          type="password"
          required
          className="rounded border p-2"
          autoComplete="current-password"
        />
      </label>
      <button type="submit" className="rounded bg-blue-600 p-2 font-medium text-white">
        {t("auth.submit")}
      </button>
      {note && <p role="status">{t("auth.notImplemented")}</p>}
    </form>
  );
}
