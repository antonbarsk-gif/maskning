# Källor och avgränsningar

Detta projekt är ett tekniskt beslutsstöd för maskering. Det gör inte en juridiskt bindande sekretessprövning.

## Primära källor

- IMY, känsliga personuppgifter: https://www.imy.se/verksamhet/dataskydd/det-har-galler-enligt-gdpr/introduktion-till-gdpr/personuppgifter/kansliga-personuppgifter/
- IMY, personnummer och samordningsnummer: https://www.imy.se/verksamhet/dataskydd/det-har-galler-enligt-gdpr/introduktion-till-gdpr/personuppgifter/personnummer/
- IMY, personuppgifter som rör lagöverträdelser: https://www.imy.se/verksamhet/dataskydd/det-har-galler-enligt-gdpr/personuppgifter-som-ror-lagovertradelser/
- GDPR, artikel 9 och 10, EUR-Lex: https://eur-lex.europa.eu/legal-content/SV/TXT/?uri=CELEX:32016R0679
- Offentlighets- och sekretesslag (2009:400), Riksdagen: https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/offentlighets-och-sekretesslag-2009400_sfs-2009-400/
- Lag (2018:218) med kompletterande bestämmelser till EU:s dataskyddsförordning, Riksdagen: https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/lag-2018218-med-kompletterande-bestammelser_sfs-2018-218/
- Sveriges Domstolar om AI-baserad maskning: https://www.domstol.se/om-sveriges-domstolar/utveckling-och-innovation/sekretessbelagda-uppgifter-maskeras-med-hjalp-av-ai/
- OpenAI Privacy Filter release: https://openai.com/index/introducing-openai-privacy-filter/
- OpenAI Privacy Filter GitHub: https://github.com/openai/privacy-filter

## Praktiska slutsatser för MVP

- Känsliga personuppgifter enligt GDPR artikel 9 hanteras som högriskkategorier.
- Personnummer och samordningsnummer behandlas som extra skyddsvärda, även om de inte är artikel 9-kategorier.
- Uppgifter om lagöverträdelser hanteras separat och kräver alltid mänsklig granskning.
- OSL-stöd byggs som regelmodul per verksamhetsområde, inte som komplett juridisk expertmotor.
- AI får föreslå och motivera, men inte fatta slutligt beslut.
- OpenAI Privacy Filter körs lokalt och används som ett extra PII-detektionslager, men är inte anonymisering, certifiering eller ersättning för mänsklig granskning.
