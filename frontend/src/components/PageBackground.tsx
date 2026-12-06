"use client";

import React from "react";
import { getRouteTheme, UNIQUE_BG_IMAGES } from "@/lib/theme";

export default function PageBackground({ viewKey }: { viewKey: string }) {
  const theme = getRouteTheme(viewKey);
  const isLogin = viewKey === "login";
  const isHq = viewKey === "hq";

  return (
    <div className="fixed inset-0 -z-20 overflow-hidden pointer-events-none bg-[#06090B]">
      {/* Preload & crossfade all 9 custom backgrounds */}
      {UNIQUE_BG_IMAGES.map((imgSrc) => {
        const active = imgSrc === theme.image;
        const isBaseFramed =
          imgSrc.includes("bg-login.png") || imgSrc.includes("bg-main-agent.png");
        const scaleClass = isBaseFramed
          ? isLogin && active
            ? "bg-drift-soft"
            : "scale-100"
          : isHq && active
          ? "bg-drift-25 origin-top-left"
          : "scale-[1.12] origin-top-left";
        return (
          <img
            key={imgSrc}
            src={imgSrc}
            alt=""
            className={`absolute inset-0 w-full h-full object-cover object-center transition-opacity duration-700 ease-out ${scaleClass} ${
              active ? "opacity-100" : "opacity-0"
            }`}
          />
        );
      })}

      {/* Clean Dark Readability Scrim (preserves background image depth without harsh neon overlays) */}
      {isLogin ? (
        <div className="absolute inset-0 bg-gradient-to-b from-[#04070B]/60 via-[#04070B]/30 to-[#04070B]/55" />
      ) : isHq ? (
        <div className="absolute inset-0 bg-gradient-to-br from-[#06090B]/78 via-[#06090B]/60 to-[#06090B]/76" />
      ) : (
        <div className="absolute inset-0 bg-gradient-to-br from-[#06090B]/82 via-[#06090B]/66 to-[#06090B]/80" />
      )}

      {/* Subtle Ambient Accent Wash */}
      <div
        className="absolute inset-0 transition-all duration-700"
        style={{
          background: `radial-gradient(circle at 78% 18%, ${theme.washTint}, transparent 58%)`,
        }}
      />
    </div>
  );
}
