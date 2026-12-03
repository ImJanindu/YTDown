export function AmbientBackground() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 -z-10 overflow-hidden bg-[#080a11]"
    >
      {/* Subtle architectural glow mesh */}
      <div
        className="absolute inset-0 opacity-60"
        style={{
          backgroundImage:
            'radial-gradient(circle at 50% 0%, rgba(124, 58, 237, 0.14), transparent 55%), radial-gradient(circle at 80% 90%, rgba(244, 63, 94, 0.1), transparent 50%)',
        }}
      />

      {/* Ambient floating aurora orbs that illuminate frosted glass panels */}
      <div className="animate-orb-a absolute -top-24 left-[12%] h-[420px] w-[420px] rounded-full bg-rose-500/16 blur-[130px]" />
      <div className="animate-orb-b absolute top-[38%] right-[8%] h-[460px] w-[460px] rounded-full bg-violet-600/18 blur-[145px]" />
      <div className="animate-orb-a absolute -bottom-32 left-[35%] h-[380px] w-[380px] rounded-full bg-indigo-500/14 blur-[135px]" />

      {/* Subtle hairline dot grid for depth */}
      <div
        className="absolute inset-0 opacity-[0.07]"
        style={{
          backgroundImage: 'radial-gradient(rgba(255, 255, 255, 0.5) 1px, transparent 1px)',
          backgroundSize: '32px 32px',
          maskImage: 'radial-gradient(ellipse 75% 65% at 50% 42%, black 25%, transparent 100%)',
          WebkitMaskImage:
            'radial-gradient(ellipse 75% 65% at 50% 42%, black 25%, transparent 100%)',
        }}
      />
    </div>
  );
}

