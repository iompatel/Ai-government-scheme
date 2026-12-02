import type { AppProps } from 'next/app';
import Head from 'next/head';
import '../styles/globals.css';

export default function App({ Component, pageProps }: AppProps) {
  return (
    <>
      <Head>
        <title>YojanaMitra — Government Scheme Eligibility Checker</title>
        <meta
          name="description"
          content="Check which Indian government welfare schemes your details match, in English, Hindi or Gujarati. Rules-verified results with official links."
        />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
      </Head>
      <Component {...pageProps} />
    </>
  );
}
