"use client";
/* Editorial hero: eyebrow, serif H1, stat line, tilted field-note card + orbit ellipses. */

export function Hero() {
  return (
    <section className="border-b border-[#E2E0D8]">
      <div className="grid gap-10 px-5 py-10 sm:px-7 md:py-12 lg:grid-cols-[7fr_5fr] lg:gap-8 lg:px-9 lg:py-12">
        <div className="flex max-w-[560px] flex-col justify-center">
          <p className="flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.14em] text-[#1A1A18]">
            <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-[#0A6847]" />
            Academic credibility, clarified
          </p>
          <h1 className="mt-5 font-serif text-[42px] leading-[0.98] tracking-[-0.01em] text-[#1A1A18] sm:text-[54px] lg:text-[60px]">
            Read between
            <br />
            <em className="text-[#0A6847]">the citations.</em>
          </h1>
          <p className="mt-5 max-w-[420px] text-[14px] leading-relaxed text-[#4E4D48] sm:text-[15px]">
            Studex helps you understand whether a paper deserves your trust — before it enters your bibliography.
          </p>
          <p className="mt-8 flex flex-wrap items-center gap-3 font-mono text-[10px] uppercase tracking-[0.12em] text-[#6E6E68]">
            <span className="text-[#1A1A18]">04,821 papers indexed</span>
            <span aria-hidden="true" className="h-px w-10 bg-[#C8C6BC]" />
            <span>Last sync · 4 min ago</span>
          </p>
        </div>

        {/* tilted field-note card + orbits */}
        <div className="relative hidden min-h-[300px] items-center justify-center overflow-hidden sm:flex lg:scale-100">
          {/* orbit ellipses */}
          <svg aria-hidden="true" className="pointer-events-none absolute left-1/2 top-1/2 h-[110%] w-[130%] -translate-x-1/2 -translate-y-1/2" viewBox="0 0 400 300" fill="none" preserveAspectRatio="none">
            <ellipse cx="200" cy="150" rx="190" ry="115" stroke="#B5CEC4" strokeWidth="1" />
            <ellipse cx="200" cy="150" rx="160" ry="135" stroke="#B5CEC4" strokeWidth="1" />
            <circle cx="390" cy="150" r="3" fill="#0A6847" />
          </svg>

          {/* back card */}
          <div aria-hidden="true" className="absolute h-[240px] w-[270px] rotate-[6deg] border border-[#DCDAD0] bg-[#ECEAE1]" />
          {/* main card */}
          <div className="relative w-[280px] rotate-[-4deg] border border-[#D5D3C9] bg-[#FCFBF7] p-5">
            <p className="font-mono text-[9px] uppercase tracking-[0.16em] text-[#8E8D86]">Studex / Field note 04</p>
            <p className="mt-3 font-serif text-[26px] leading-[1.05] text-[#1A1A18]">
              Trust is
              <br />
              <em className="text-[#0A6847]">traceable.</em>
            </p>
            <div aria-hidden="true" className="mt-4 space-y-2.5">
              <div className="h-px bg-[#EAE8DF]" />
              <div className="h-px bg-[#EAE8DF]" />
              <div className="h-px w-3/4 bg-[#EAE8DF]" />
              <div className="h-px w-1/2 bg-[#EAE8DF]" />
            </div>
            <p className="mt-4 font-mono text-[9px] tracking-[0.08em] text-[#6E6E68]">10.1038/S41586-024-07111-8</p>
          </div>
        </div>
      </div>
    </section>
  );
}
