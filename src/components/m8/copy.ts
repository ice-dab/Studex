// M8: teks baru pasangan [EN, MS]. Sumber tunggal untuk dialog hapus, pop-up target, settings akun.
export type L = "en" | "ms";
export type Pair = readonly [string, string];
export const tr = (lang: L, p: Pair): string => (lang === "en" ? p[0] : p[1]);

export const M = {
  cancel: ["Cancel", "Batal"],
  delete: ["Delete", "Padam"],
  deleting: ["Deleting…", "Memadam…"],
  delWsT: ["Delete this workspace?", "Padam ruang kerja ini?"],
  delWsB: ["All its projects, documents, chat sessions and saved links are removed. Your uploaded files stay in My Library. This cannot be undone.", "Semua projek, dokumen, sesi sembang dan pautan tersimpan dipadam. Fail yang dimuat naik kekal dalam Pustaka Saya. Tindakan ini tidak boleh dibatalkan."],
  delProjT: ["Delete this project?", "Padam projek ini?"],
  delProjB: ["Its chat sessions are removed. Your uploaded files stay in My Library. This cannot be undone.", "Sesi sembangnya dipadam. Fail yang dimuat naik kekal dalam Pustaka Saya. Tindakan ini tidak boleh dibatalkan."],
  delItemT: ["Delete this item?", "Padam item ini?"],
  delItemB: ["The file and every link to it are removed from all workspaces. This cannot be undone.", "Fail dan semua pautan kepadanya dipadam daripada semua ruang kerja. Tindakan ini tidak boleh dibatalkan."],
  delSessT: ["Delete this session?", "Padam sesi ini?"],
  delSessB: ["Its messages are removed. This cannot be undone.", "Mesejnya dipadam. Tindakan ini tidak boleh dibatalkan."],
  typeToConfirm: ["Type to confirm:", "Taip untuk mengesahkan:"],
  delFail: ["Could not delete. Try again in a moment.", "Tidak dapat memadam. Cuba sebentar lagi."],
  delNA: ["Delete is not available on the server yet. Nothing was removed.", "Padam belum tersedia di pelayan. Tiada apa dipadam."],
  // settings akun
  acct: ["Account", "Akaun"],
  acctSub: ["Sign out on this device, or remove your account for good.", "Log keluar di peranti ini, atau padam akaun anda selama-lamanya."],
  logout: ["Log out", "Log keluar"],
  delAcct: ["Delete account", "Padam akaun"],
  delAcctT: ["Delete your account?", "Padam akaun anda?"],
  delAcctB: ["Your profile, workspaces, projects, documents, files and history are removed for good. This cannot be undone. Type the word and enter your password to confirm.", "Profil, ruang kerja, projek, dokumen, fail dan sejarah anda dipadam selama-lamanya. Tindakan ini tidak boleh dibatalkan. Taip perkataan dan masukkan kata laluan untuk mengesahkan."],
  password: ["Password", "Kata laluan"],
  pwRequired: ["Enter your password.", "Masukkan kata laluan anda."],
  pwWrong: ["Wrong password.", "Kata laluan salah."],
  // pop-up target
  convT: ["Convert to…", "Tukar kepada…"],
  convSub: ["Pick the output type for", "Pilih jenis output untuk"],
  trT: ["Choose the transcript format", "Pilih format transkrip"],
  trSub: ["Pick how to save the transcript of", "Pilih cara menyimpan transkrip untuk"],
  sameType: ["Same type as your file", "Jenis sama dengan fail anda"],
  noFrom: ["Not available from this file type", "Tidak tersedia daripada jenis fail ini"],
  convert: ["Convert", "Tukar"],
  transcribe: ["Transcribe", "Transkrip"],
  loadingTargets: ["Loading output types", "Memuatkan jenis output"],
  targetsErr: ["Could not load the output types. Try again.", "Jenis output tidak dapat dimuatkan. Cuba lagi."],
  targetsEmpty: ["No output type is available for this file.", "Tiada jenis output tersedia untuk fail ini."],
  retry: ["Try again", "Cuba lagi"],
  close: ["Close", "Tutup"],
  // workspace / general
  wsDel: ["Delete workspace", "Padam ruang kerja"],
  projDel: ["Delete project", "Padam projek"],
  sessDel: ["Delete session", "Padam sesi"],
  general: ["General", "Umum"],
  generalHint: ["Chat about the whole workspace", "Sembang tentang seluruh ruang kerja"],
  // library
  libTitle: ["My Library", "Pustaka Saya"],
  libLead: ["Every paper and research result from all your workspaces.", "Setiap kertas dan hasil penyelidikan daripada semua ruang kerja anda."],
  // history
  moreActions: ["More actions", "Lebih banyak tindakan"],
  // M8b R3 B5: indikator hasil konversi (file BARU, asli tetap utuh)
  converted: ["Conversion result", "Hasil konversi"],
} satisfies Record<string, Pair>;
