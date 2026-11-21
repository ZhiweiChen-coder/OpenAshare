import { landingCopy, type LandingLanguage } from "@/lib/landing-copy";
import { LandingDemoPlayer } from "@/components/landing-demo-player";
import content from "@/app/landing-content.module.css";

const demoMedia = {
  src: "/marketing/openashare-30s-product.mp4",
  poster: "/marketing/openashare-30s-product.jpg",
  duration: 30,
};

export function LandingWorkflows({ language }: { language: LandingLanguage }) {
  return (
    <figure className={content.demo} id="demo">
      <LandingDemoPlayer media={demoMedia} label={landingCopy[language].demoLabel} language={language} />
    </figure>
  );
}
