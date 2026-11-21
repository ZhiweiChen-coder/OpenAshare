"use client";

import Image from "next/image";
import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { landingCopy, type LandingLanguage } from "@/lib/landing-copy";
import styles from "@/app/landing.module.css";

const repository = "https://github.com/ZhiweiChen-coder/OpenAshare";

export function LandingHeader({
  language,
  sectionBase = "",
  stars = null,
  showWorkspaceLink = true,
}: {
  language: LandingLanguage;
  sectionBase?: string;
  stars?: ReactNode;
  showWorkspaceLink?: boolean;
}) {
  const copy = landingCopy[language];
  const sectionHref = (section: string) => `${sectionBase}#${section}`;
  const [open, setOpen] = useState(false);
  const linksRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    linksRef.current?.querySelector("a")?.focus();

    const dismissOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
        menuRef.current?.focus();
      }
    };
    const dismissOnOutsidePress = (event: PointerEvent) => {
      const target = event.target;
      if (target instanceof Node && !linksRef.current?.contains(target) && !menuRef.current?.contains(target)) {
        setOpen(false);
      }
    };
    document.addEventListener("keydown", dismissOnEscape);
    document.addEventListener("pointerdown", dismissOnOutsidePress);
    return () => {
      document.removeEventListener("keydown", dismissOnEscape);
      document.removeEventListener("pointerdown", dismissOnOutsidePress);
    };
  }, [open]);
  return (
    <header className={styles.header}>
      <a className={styles.skip} href="#content">{copy.skip}</a>
      <nav className={`${styles.wrap} ${styles.nav}`} aria-label={language === "en" ? "Main navigation" : "主导航"}>
        <Link href={`/landing?lang=${language}`} className={styles.brand}>
          <Image src="/favicon.svg" width={34} height={34} alt="" loading="eager" />
          OpenAshare
        </Link>
        <div className={styles.navLinks} id="landing-navigation" data-open={open} ref={linksRef}>
          <a href={sectionHref("experience")} onClick={() => setOpen(false)}>{copy.experience}</a>
          <a href={sectionHref("journal")} onClick={() => setOpen(false)}>{copy.journal}</a>
          <a href={sectionHref("open-source")} onClick={() => setOpen(false)}>{copy.approach}</a>
          {showWorkspaceLink && (
            <Link className={styles.mobileBeta} href={`/work?lang=${language}`}>{copy.primary}</Link>
          )}
        </div>
        <div className={styles.navRight}>
          <a
            className={showWorkspaceLink ? styles.navGithub : `${styles.navGithub} ${styles.landingNavGithub}`}
            href={repository}
            target="_blank"
            rel="noopener noreferrer"
            aria-label="GitHub"
          >
            <svg width="15" height="15" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
              <path d="M8 0C3.58 0 0 3.58 0 8a8 8 0 0 0 5.47 7.59c.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.65 7.65 0 0 1 4 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z" />
            </svg>
            <span>GitHub</span>{stars}
          </a>
          <Link className={styles.language} href={`/landing?lang=${language === "en" ? "zh" : "en"}`} aria-label={language === "en" ? "切换为中文" : "Switch to English"} hrefLang={language === "en" ? "zh" : "en"}>{language === "en" ? "中文" : "EN"}</Link>
          {showWorkspaceLink && (
            <Link className={styles.navBeta} href={`/work?lang=${language}`}>{copy.primary}</Link>
          )}
          <button ref={menuRef} className={styles.menuButton} type="button" aria-label={open ? copy.close : copy.menu} aria-expanded={open} aria-controls="landing-navigation" onClick={() => setOpen((current) => !current)}>
            <span aria-hidden="true" className={styles.menuIcon} />
          </button>
        </div>
      </nav>
    </header>
  );
}
