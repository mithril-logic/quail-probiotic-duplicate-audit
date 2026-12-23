# Source manifest

Four JATS full-text XML files of open-access articles (CC BY-NC-ND 4.0), bundled unmodified.
SHA-256 checksums are also in `data/SHA256SUMS` and are verified by `scripts/reproduce.py`.

| File | Article | DOI | PMCID | Bytes | SHA-256 |
|---|---|---|---|---:|---|
| `PMC7772674.xml` | Abou-Kassem et al., *Poultry Science* 100(1):84–93 | [10.1016/j.psj.2020.04.019](https://doi.org/10.1016/j.psj.2020.04.019) | PMC7772674 | 142356 | `b0751a72340147df42df9252535382fe88e3da77cac40eacbe174df927cdfecc` |
| `PMC8325023.xml` | Nour et al., *Saudi Journal of Biological Sciences* 28(8):4532–4541 | [10.1016/j.sjbs.2021.04.054](https://doi.org/10.1016/j.sjbs.2021.04.054) | PMC8325023 | 171756 | `8d518311faa29c3fda671cb8a3e25391c4199b3c070e6a1ecf0f26c8425a56a0` |
| `PMC8851265.xml` | Arif et al., *Poultry Science* 101(4):101702 | [10.1016/j.psj.2022.101702](https://doi.org/10.1016/j.psj.2022.101702) | PMC8851265 | 147144 | `eddfb98ced21052273649f8a37ae3a6e37c28a164a6a7ec5e51ad975870bedfd` |
| `PMC8913552.xml` | Arif et al., *Saudi Journal of Biological Sciences* 29(3):1604–1610 | [10.1016/j.sjbs.2021.11.002](https://doi.org/10.1016/j.sjbs.2021.11.002) | PMC8913552 | 128210 | `4a5e373db9f5fad9300322957c9b1e5be4fbc0aa072b07d0153e416d5a11b2c8` |

## Official URLs

| File | Europe PMC fullTextXML | NCBI E-utilities efetch (db=pmc) | PMC article page |
|---|---|---|---|
| `PMC7772674.xml` | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7772674/fullTextXML | https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=7772674 | https://pmc.ncbi.nlm.nih.gov/articles/PMC7772674/ |
| `PMC8325023.xml` | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8325023/fullTextXML | https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=8325023 | https://pmc.ncbi.nlm.nih.gov/articles/PMC8325023/ |
| `PMC8851265.xml` | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8851265/fullTextXML | https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=8851265 | https://pmc.ncbi.nlm.nih.gov/articles/PMC8851265/ |
| `PMC8913552.xml` | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8913552/fullTextXML | https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=8913552 | https://pmc.ncbi.nlm.nih.gov/articles/PMC8913552/ |

## Checksum notes (checked 21 December 2026)

- `PMC7772674.xml` and `PMC8851265.xml` are byte-identical to the current Europe PMC fullTextXML.
- `PMC8325023.xml` and `PMC8913552.xml` are byte-identical to the NCBI E-utilities efetch output, which wraps the article in a `<pmc-articleset>` element.
  The Europe PMC fullTextXML for these two articles served on 21 December 2026 contains the same article content. It differs only in the XML declaration, the DOCTYPE, the absence of the `<pmc-articleset>` wrapper, and added processing instructions (for example `<?publisher_abbrev?>` and PDF metadata). Its checksums are therefore different:
  - Europe PMC PMC8325023: `5dc8e2f710236154aeb2c0d8f58ed54ed41837f4ac927fbfbdac16662dc8bd29`
  - Europe PMC PMC8913552: `4fff7c90b29bf740ce36aa486aca93308f9c164f413ffac23bfdf73dff79f380`
- The reproduction script parses the article content, so it gives the same results whichever packaging is used. The checksum test expects the bundled files.
