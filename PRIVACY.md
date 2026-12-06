# Privacy Policy — Brazil Data (Dify plugin)

Last updated: 2026-12-06. Publisher: Axtern Labs (plugins@axternlabs.com).

## What data the plugin processes

The plugin only processes the inputs you or your Dify app send to its tools:

- CNPJ numbers (company identifiers), CEP postal codes, years/dates, bank codes or names, NCM codes or product descriptions;
- CPF or CNPJ numbers sent to **Validate CPF/CNPJ**, which are checked locally and never sent anywhere.

Company data returned by **Look up CNPJ** is public registration data published by Receita Federal. Partner names (QSA), which are personal data, are only returned when the *Include partners* option is explicitly enabled.

## Third-party services

To perform lookups, inputs are sent over HTTPS to **BrasilAPI** (https://brasilapi.com.br), a free, open-source community service, which may in turn query official sources such as Receita Federal, Correios and Banco Central. BrasilAPI's own terms apply: https://github.com/BrasilAPI/BrasilAPI.

No data is shared with any other third party.

## Storage and logging

- The plugin does **not** collect, store or retain any user data. It keeps no database, cache or persistent storage.
- The plugin does **not** log tool inputs or outputs. Your Dify instance may keep its own workflow/conversation logs according to its configuration.

## LGPD

Because the plugin does not store personal data, it does not act as a data controller for stored data. You are responsible for having a lawful basis (LGPD, Law 13.709/2018) for the personal data you choose to process through your Dify applications, including partner names when that option is enabled.

## Contact

Questions about this policy: plugins@axternlabs.com
