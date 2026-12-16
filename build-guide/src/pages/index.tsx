import type {ReactNode} from 'react';
import clsx from 'clsx';
import Link from '@docusaurus/Link';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import useBaseUrl from '@docusaurus/useBaseUrl';
import Layout from '@theme/Layout';
import Heading from '@theme/Heading';

import styles from './index.module.css';

type FeatureCard = {
  title: string;
  badge: string;
  description: string;
  to: string;
  cta: string;
};

const FEATURE_CARDS: FeatureCard[] = [
  {
    title: 'Tools & Extra Equipment',
    badge: 'Checklist',
    description:
      'Complete shopping list before you start: M4/M3 hardware, glue types, clamps, 2-player joysticks & buttons, speakers, LED marquee lighting, and Raspberry Pi / mini PC compute.',
    to: '/docs/tools-and-equipment',
    cta: 'View Full Equipment List',
  },
  {
    title: 'Slicer & 340 mm Plate Plan',
    badge: '39 STLs · 23 Plates',
    description:
      'Start with the 4-piece fit-test coupon, tune your 0.4 mm / 0.6 mm PETG or PLA+ slicer settings for speed and stiffness, and batch all 38 cabinet tiles onto 23 plates.',
    to: '/docs/printing-and-slicer-guide',
    cta: 'Open Print & Plate Guide',
  },
  {
    title: 'Furniture-Style Assembly Manual',
    badge: 'Steps 0–11 · Engraved Codes',
    description:
      'Every piece has its code (SL1–K2) engraved on the inside face, paired with 12 illustrated furniture-manual diagrams showing exact insertion order, glue joints, and M4 hardware.',
    to: '/docs/assembly/parts-inventory',
    cta: 'Open Parts & Step Manual',
  },
  {
    title: 'Parametric Customization',
    badge: 'Python CAD',
    description:
      'Regenerate STLs anytime to dial in press-fit tolerance, cut your exact monitor bezel window in Panel C, or adjust button hole diameters and joystick recesses.',
    to: '/docs/customization',
    cta: 'Customize CAD Parameters',
  },
];

function HomepageHeader() {
  const {siteConfig} = useDocusaurusContext();
  const heroImg = useBaseUrl('/img/03_assembled_3d_views.png');

  return (
    <header className={clsx('hero', styles.heroBanner)}>
      <div className="container">
        <div className={styles.heroGrid}>
          <div className={styles.heroCopy}>
            <span className={styles.heroEyebrow}>
              1:1 Scale · Support-Free · 466.7 × 431.8 × 709.3 mm
            </span>
            <Heading as="h1" className={clsx('hero__title', styles.heroTitle)}>
              {siteConfig.title}
            </Heading>
            <p className={clsx('hero__subtitle', styles.heroSubtitle)}>
              {siteConfig.tagline}
            </p>
            <div className={styles.buttons}>
              <Link
                className="button button--primary button--lg"
                to="/docs/intro">
                Start the Build Guide →
              </Link>
              <Link
                className="button button--outline button--secondary button--lg"
                to="/docs/tools-and-equipment">
                Tools &amp; Equipment Checklist
              </Link>
            </div>
          </div>
          <div className={styles.heroVisual}>
            <img
              src={heroImg}
              alt="Assembled and exploded 3D views of the 3D-printed bar-top arcade cabinet"
              className={styles.heroImage}
            />
          </div>
        </div>
      </div>
    </header>
  );
}

export default function Home(): ReactNode {
  const {siteConfig} = useDocusaurusContext();
  return (
    <Layout
      title={siteConfig.title}
      description="Complete 3D printing, tools, equipment, and assembly guide for the 1:1 scale 3D-printed Bar-Top Arcade Cabinet.">
      <HomepageHeader />
      <main className={styles.mainSection}>
        <div className="container">
          <div className={styles.cardGrid}>
            {FEATURE_CARDS.map((card) => (
              <div key={card.title} className={styles.card}>
                <span className={styles.cardBadge}>{card.badge}</span>
                <Heading as="h2" className={styles.cardTitle}>
                  {card.title}
                </Heading>
                <p className={styles.cardDesc}>{card.description}</p>
                <Link className={styles.cardLink} to={card.to}>
                  {card.cta} →
                </Link>
              </div>
            ))}
          </div>
        </div>
      </main>
    </Layout>
  );
}
