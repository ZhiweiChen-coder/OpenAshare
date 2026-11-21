import type { Metadata } from "next";
import { Suspense } from "react";
import { GitHubStarCount } from "@/components/github-star-count";
import Link from "next/link";
import { cookies } from "next/headers";
import { LandingHeader } from "@/components/landing-header";
import { LandingWorkflows } from "@/components/landing-workflows";
import { LandingJournal } from "@/components/landing-journal";
import { landingCopy, type LandingLanguage } from "@/lib/landing-copy";
import { landingDetails } from "@/lib/landing-details";
import { landingStructuredData, localizedMetadata, serializeStructuredData } from "@/lib/seo";
import styles from "@/app/landing.module.css";
import content from "@/app/landing-content.module.css";

const repository = "https://github.com/ZhiweiChen-coder/OpenAshare";
type Props = { searchParams: Promise<{ lang?: string | string[] }> };

async function getLanguage(searchParams: Props["searchParams"]): Promise<LandingLanguage> {
  const { lang } = await searchParams;
  const requested = Array.isArray(lang) ? lang[0] : lang;
  if (requested === "en" || requested === "zh") return requested;
  return (await cookies()).get("openashare-language")?.value === "zh" ? "zh" : "en";
}

export async function generateMetadata({ searchParams }: Props): Promise<Metadata> {
  const language = await getLanguage(searchParams);
  const copy = landingCopy[language];
  return localizedMetadata({ path: "/landing", language, title: copy.title, description: copy.description });
}

export default async function LandingPage({ searchParams }: Props) {
  const language = await getLanguage(searchParams);
  const copy = landingCopy[language];
  const detail = landingDetails[language];
  const workHref = `/work?lang=${language}`;
  const featureLinks = {
    agent: workHref,
    charts: `${workHref}&symbol=US.MU`,
    news: `${workHref}&context=news`,
    portfolio: `${workHref}&context=portfolio`,
  };
  const structuredData = landingStructuredData(language, copy.description);
  const faqData = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    inLanguage: language === "zh" ? "zh-CN" : "en",
    mainEntity: detail.faqs.map(item => ({
      "@type": "Question",
      name: item.title,
      acceptedAnswer: { "@type": "Answer", text: item.body },
    })),
  };

  return (
    <div className={`${styles.page} ${content.home}`} lang={language === "zh" ? "zh-CN" : "en"}>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: serializeStructuredData([structuredData, faqData]) }} />
      <LandingHeader
        language={language}
        stars={<Suspense fallback={null}><GitHubStarCount /></Suspense>}
        showWorkspaceLink={false}
      />
      <main id="content" tabIndex={-1}>
        <section className={`${content.hero} ${styles.wrap}`} id="experience" aria-labelledby="hero-title" tabIndex={-1}>
          <LandingWorkflows language={language} />
          <div className={content.heroCopy}>
            <h1 id="hero-title">{copy.headline}</h1>
            <p className={content.support}>{copy.support}</p>
            <div className={content.actions}>
              <Link className={styles.primary} href={workHref}>{copy.primary}<span aria-hidden="true">→</span></Link>
            </div>
          </div>
        </section>
        <section className={`${content.section} ${styles.wrap}`} id="features" aria-labelledby="features-title">
          <h2 className={content.sectionHeading} id="features-title">{copy.featuresTitle}</h2>
          <ul className={content.features}>
            {copy.features.map((feature) => (
              <li key={feature.id}>
                <Link href={featureLinks[feature.id]} className={content.feature}>
                  <div>
                    <h3>{feature.title}</h3>
                    <p>{feature.description}</p>
                  </div>
                  <span aria-hidden="true">↗</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
        <section className={`${content.section} ${styles.wrap}`} id="journal" aria-labelledby="journal-title" tabIndex={-1}>
          <h2 className={content.sectionHeading} id="journal-title">{detail.journal}</h2>
          <LandingJournal language={language} />
        </section>
        <section className={content.openSource} id="open-source" aria-labelledby="source-title" tabIndex={-1}>
          <div className={`${styles.wrap} ${content.sourceGrid}`}>
            <div>
              <h2 id="source-title">{detail.sourceTitle}</h2>
              <p>{detail.sourceBody}</p>
              <a className={content.sourceLink} href={repository} target="_blank" rel="noopener noreferrer">
                {detail.sourceLink} <span aria-hidden="true">↗</span>
              </a>
            </div>
            <div className={content.quickstart}>
              <h3>{detail.setupTitle}</h3>
              <ol>{detail.setupSteps.map((step) => <li key={step}>{step}</li>)}</ol>
              <a href={`${repository}#quick-start`} target="_blank" rel="noopener noreferrer">
                {detail.setupLink} <span aria-hidden="true">↗</span>
              </a>
            </div>
          </div>
        </section>
        <section className={`${content.section} ${styles.wrap}`} id="faq" aria-labelledby="faq-title">
          <h2 className={content.sectionHeading} id="faq-title">{detail.faqTitle}</h2>
          <div className={content.faq}>
            {detail.faqs.map((item) => (
              <details key={item.title}>
                <summary>{item.title}<span aria-hidden="true">+</span></summary>
                <p>{item.body}</p>
              </details>
            ))}
          </div>
          <p id="data-handling" className={content.dataHandling}>{detail.dataHandling}</p>
        </section>
      </main>
      <footer className={content.footer}>
        <div className={styles.wrap}>
          <div className={content.footerTop}>
            <Link href={`/landing?lang=${language}`} className={styles.footerBrand}>OpenAshare</Link>
            <div>
              <a href="#data-handling">{detail.data}</a>
              <a href={`${repository}/issues`} target="_blank" rel="noopener noreferrer">{detail.contact} ↗</a>
              <a href={repository} target="_blank" rel="noopener noreferrer">GitHub ↗</a>
              <Link href={`/landing?lang=${language === "en" ? "zh" : "en"}`}>{language === "en" ? "中文" : "English"}</Link>
            </div>
          </div>
          <p>{detail.risk}</p>
          <p>{detail.credits}</p>
          <a href="https://github.com/ZhiweiChen-coder" target="_blank" rel="noopener noreferrer">{detail.maintainer} ↗</a>
        </div>
      </footer>
    </div>
  );
}
