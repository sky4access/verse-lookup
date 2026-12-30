# Verse lookup — design

A new browser app. One page: paste one Bible reference, or a list, and read the verses. Korean references return 개역개정 (KRV). English references return ESV. Results can be downloaded as Markdown or saved as a Google Doc.

This design does not reuse the existing gobible command-line project. That code is out of date, and the new app gets its own parser, book-name table, page, and exports. The two SQLite files are the only data source.

## What the databases contain

Both files are SQLite 3 with one table:

```sql
bible(book, chapter, verse, content)
-- primary key (book, chapter, verse)
```

| File | Verses | Books | Empty `content` |
| --- | --- | --- | --- |
| `KRV.SQLite3` | 31,102 | 1–66 | none |
| `ESV.SQLite3` | 31,103 | 1–66 | 17 verses |

Book numbers are the usual Protestant order: 1 Genesis / 창세기 through 66 Revelation / 요한계시록. Chapter and verse numbers start at 1. There are no gaps inside a chapter: every chapter’s verse numbers run from 1 through the last verse with no missing numbers. The 17 empty ESV verses are real rows with `content = ''`.

The only key that exists in one file and not the other is 2 Corinthians 13:14, which is in ESV only. KRV ends that chapter at 13:13. The same closing blessing is KRV 13:13 and ESV 13:14:

- KRV 고린도후서 13:13: `주 예수 그리스도의 은혜와 하나님의 사랑과 성령의 교통하심이 너희 무리와 함께 있을지어다`
- ESV 2 Corinthians 13:14: `<pb/><f>ⓨ</f> The grace of the Lord Jesus Christ and <f>ⓩ</f>the love of God and <f>ⓐ</f>the fellowship of the Holy Spirit be with you all.`

A lookup uses the verse numbers of the translation being read. `고후 13:13` is the KRV blessing. `2 Corinthians 13:14` is the ESV blessing. `2 Corinthians 13:14` is an error, because ESV is not selected for Korean input and KRV has no 13:14. The app does not renumber verses to make the two translations match.

KRV `content` is plain Korean text. 125 KRV verses contain square brackets, used for Psalm titles and for passages marked as textual notes. Those brackets stay in the displayed text.

Example, John 1:1:

- KRV: `태초에 말씀이 계시니라 이 말씀이 하나님과 함께 계셨으니 이 말씀은 곧 하나님이시니라`
- ESV, as stored: `<pb/><f>ⓐ</f> In the beginning was <f>ⓑ</f>the Word, and <f>ⓒ</f>the Word was with God, and <f>ⓓ</f>the Word was God.`

ESV John 1:1–3 as stored:

```
1  <pb/><f>ⓐ</f> In the beginning was <f>ⓑ</f>the Word, and <f>ⓒ</f>the Word was with God, and <f>ⓓ</f>the Word was God.
2  He was in the beginning with God.
3  <f>ⓔ</f> All things were made through him, and without him was not any thing made that was made.
```

ESV John 5:4 is one of the 17 empty verses. KRV John 5:4 has text. The empty ESV rows are:

Matthew 12:47, 17:21, 18:11, 23:14; Mark 7:16, 9:44, 9:46, 11:26, 15:28; Luke 17:36, 23:17; John 5:4; Acts 8:37, 15:34, 24:7, 28:29; Romans 16:24.

ESV markup found in the file, with counts of opening tags:

| Tag | Role in this file |
| --- | --- |
| `<f>…</f>` | Footnote marker only (`ⓐ` or `[1]`). The footnote text itself is not in the database. |
| `<pb/>` and a few `</pb>` | Page or paragraph break. |
| `<t>…</t>` | Poetry line. |
| `<J>…</J>` | Words of Jesus. |
| `<i>…</i>` | Usually `Selah`. |
| `<e>…</e>` | Section heading sitting inside a verse, for example `David and Abigail`. |
| `<n>…</n>` | A manuscript note marker, used at Mark 16:9 and John 7:53. |

26,661 ESV verses contain at least one tag. No verse in either file contains a newline. Psalm superscriptions are stored in KRV verse 1, in brackets. They are not stored in the ESV rows. John 7:53 and Mark 16:9 include the English manuscript note in the verse text, plus `[[` / `]]` around the disputed passage.

## Recommended architecture

Build one small web server and one HTML page. The server opens both SQLite files read-only, looks up verses, and returns cleaned text. The page is what Daniel opens in a browser. There is no separate frontend build and no database conversion.

Recommendation: a new standalone app, deployed as one container on AWS App Runner. The two SQLite files live in a private S3 bucket. On startup the container downloads both files to local disk and opens them read-only. Lookups never query S3.

Main tradeoff: the running app sees the database files from its last start. Replacing a file in S3 takes effect on the next deploy or restart. Bundling the files inside the container image would avoid the download, and would also tie every Bible-file update to an app rebuild. S3 keeps the files in AWS as their own objects, which matches the deploy requirement, at the cost of that restart.

Why this shape:

- The files are small (about 6 MB and 13 MB) and read-only. SQLite on local disk is enough.
- One process is simpler to run and to open in a browser than a split frontend and API.
- App Runner gives HTTPS and a URL without managing a server. A single Lightsail or EC2 instance would also work; App Runner is the default because there is no machine to maintain.

The app has three parts:

1. Page: a textarea, a Look up button, the results, and two export buttons.
2. Lookup API: `POST /api/lookup` with the raw text. The response is the list of results and per-item errors. The page and both exports use this same result list.
3. Export: Markdown is built in the browser from that result list. Google Doc export is a server call, because it needs the Google sign-in token.

Suggested request flow: the browser sends the textarea text. The server splits, parses, detects language per reference, queries KRV or ESV, cleans ESV markup, and returns ordered results. The page renders them. Export reuses the rendered results, so the file matches the page.

## Input parsing

The textarea accepts one reference, or several separated by commas or newlines. Blank lines and extra spaces are ignored. Each reference is parsed on its own. One bad reference does not cancel the others.

### Language

Language is decided per reference, from the book name:

- If the book name contains Hangul, the reference is Korean and the verse is read from KRV.
- Otherwise the reference is English and the verse is read from ESV.

A mixed list is allowed. `요 1:1, John 1:1` returns KRV for the first and ESV for the second. Digits, colons, and range marks do not decide language.

### Accepted forms

Book name, then chapter, then verse. A space between the book and the chapter is optional for Korean (`요1:1` and `요 1:1`). English numbered books may be written `1 John`, `1John`, or `I John`. Matching ignores English case and ignores periods in abbreviations (`Jn.`).

Ranges stay inside one chapter:

- `John 1:1-12`
- `John 1:1 ~ 12`
- `John 1:1~12`
- `John 1:1 – 12` (en dash)
- `요한복음 1:1-12`
- `요 1:1 ~ 12`

The end of a range may repeat the chapter (`John 1:1-1:12`) when that chapter is the same. A single verse is a range of one.

One-chapter books accept the verse with or without chapter 1: `Jude 3`, `Jude 1:3`, `유 3`, `유 1:3`. The five one-chapter books are Obadiah, Philemon, 2 John, 3 John, and Jude.

### Book names

The new app ships its own name table. Each book has one Korean display name, one English display name, and a list of accepted aliases. Display names:

창세기, 출애굽기, 레위기, 민수기, 신명기, 여호수아, 사사기, 룻기, 사무엘상, 사무엘하, 열왕기상, 열왕기하, 역대상, 역대하, 에스라, 느헤미야, 에스더, 욥기, 시편, 잠언, 전도서, 아가, 이사야, 예레미야, 예레미야애가, 에스겔, 다니엘, 호세아, 요엘, 아모스, 오바댜, 요나, 미가, 나훔, 하박국, 스바냐, 학개, 스가랴, 말라기, 마태복음, 마가복음, 누가복음, 요한복음, 사도행전, 로마서, 고린도전서, 고린도후서, 갈라디아서, 에베소서, 빌립보서, 골로새서, 데살로니가전서, 데살로니가후서, 디모데전서, 디모데후서, 디도서, 빌레몬서, 히브리서, 야고보서, 베드로전서, 베드로후서, 요한1서, 요한2서, 요한3서, 유다서, 요한계시록.

Genesis, Exodus, Leviticus, Numbers, Deuteronomy, Joshua, Judges, Ruth, 1 Samuel, 2 Samuel, 1 Kings, 2 Kings, 1 Chronicles, 2 Chronicles, Ezra, Nehemiah, Esther, Job, Psalms, Proverbs, Ecclesiastes, Song of Solomon, Isaiah, Jeremiah, Lamentations, Ezekiel, Daniel, Hosea, Joel, Amos, Obadiah, Jonah, Micah, Nahum, Habakkuk, Zephaniah, Haggai, Zechariah, Malachi, Matthew, Mark, Luke, John, Acts, Romans, 1 Corinthians, 2 Corinthians, Galatians, Ephesians, Philippians, Colossians, 1 Thessalonians, 2 Thessalonians, 1 Timothy, 2 Timothy, Titus, Philemon, Hebrews, James, 1 Peter, 2 Peter, 1 John, 2 John, 3 John, Jude, Revelation.

Korean aliases include the full name and the usual short name: 창, 출, 레, 민, 신, 수, 삿, 룻, 삼상, 삼하, 왕상, 왕하, 대상, 대하, 스, 느, 에, 욥, 시, 잠, 전, 아, 사, 렘, 애, 겔, 단, 호, 욜, 암, 옵, 욘, 미, 나, 합, 습, 학, 슥, 말, 마, 막, 눅, 요, 행, 롬, 고전, 고후, 갈, 엡, 빌, 골, 살전, 살후, 딤전, 딤후, 딛, 몬, 히, 약, 벧전, 벧후, 요일, 요이, 요삼, 유, 계. Also accept 창세, 요한, 마태, 마가, 누가, and 계시록.

English aliases include the full name and common short forms, including Jn, Jhn, Mt, Matt, Mk, Mr, Lk, Lu, Gen, Ex, Exod, Lev, Num, Deut, Josh, Judg, Rom, 1 Cor, 2 Cor, Gal, Eph, Phil, Col, 1 Thess, 2 Thess, 1 Tim, 2 Tim, Phlm, Heb, Jas, 1 Pet, 2 Pet, 1 Jn, 2 Jn, 3 Jn, Rev, Ps, and Psalm. `Song of Songs` and `Acts of the Apostles` are accepted as aliases. The trailing citation uses the display name, not the alias the user typed.

### Errors

Each failed reference stays in its place in the result list, with the original text and one short reason:

- The book name is not recognized.
- The chapter or verse is missing, or is not a number.
- The chapter does not exist in that translation.
- The verse does not exist in that translation. This includes `고후 13:14`.
- The range ends before it starts.
- The range crosses a chapter boundary.
- The reference asks for a whole chapter, or for a whole book.
- The same text mixes a Korean book name with an English one.

An empty textarea shows a prompt to enter a reference and does not call the server.

## Output format

Each successful reference is one result. The verse text comes first. The citation comes last, in parentheses, using the display name of the translation that was read.

Single verse:

```
태초에 말씀이 계시니라 이 말씀이 하나님과 함께 계셨으니 이 말씀은 곧 하나님이시니라 (요한복음 1:1)
```

```
In the beginning was the Word, and the Word was with God, and the Word was God. (John 1:1)
```

A range is one result. Verses are joined in order, each prefixed with its verse number in parentheses, and the trailing citation names the whole range:

```
(1) 태초에 말씀이 계시니라 이 말씀이 하나님과 함께 계셨으니 이 말씀은 곧 하나님이시니라 (2) 그가 태초에 하나님과 함께 계셨고 … (12) 영접하는 자 곧 그 이름을 믿는 자들에게는 하나님의 자녀가 되는 권세를 주셨으니 (요한복음 1:1-12)
```

```
(1) In the beginning was the Word, and the Word was with God, and the Word was God. (2) He was in the beginning with God. … (12) But to all who did receive him, who believed in his name, he gave the right to become children of God, (John 1:1-12)
```

The range label always uses a hyphen and the start and end verse: `(John 1:1-12)`, even when the user typed `~`. A one-verse “range” uses the single-verse form, with no verse-number prefix.

Results appear in the same order as the input. The page shows the translation name once above the list when every result used the same translation, and on each result when the list mixed Korean and English.

## ESV markup and empty verses

The page and both exports use the same cleaned text.

Cleaning rules:

- Remove footnote markers entirely, including the letter or number inside `<f>…</f>`. The database has no footnote text to show.
- Remove `<pb/>` and `</pb>`.
- Remove the tags `<t>`, `<J>`, `<i>`, `<e>`, and `<n>`, and keep the words inside them.
- Keep `[[` and `]]`, and keep the manuscript sentence that was inside `<n>`, because that sentence is part of the stored verse.
- Keep section-heading words, such as `Selah` and `David and Abigail`, in the verse text.
- Join poetry lines with a space, so each verse is one paragraph.
- Collapse repeated spaces left by removed tags.
- Leave KRV text unchanged, including square brackets.

An empty ESV verse is a real result. A single empty verse displays:

```
[This verse is omitted in the ESV.] (John 5:4)
```

Inside a range, the omitted verse keeps its number so the surrounding verses stay aligned:

```
(3) In these lay a multitude of invalids — blind, lame, and paralyzed. (4) [This verse is omitted in the ESV.] (5) One man was there who had been an invalid for thirty-eight years. (John 5:3-5)
```

The Korean page does not use this note. KRV has text for every stored verse, including John 5:4.

## Export

Both exports contain the same cleaned results as the page, one result per paragraph, in input order. Failed references are included as a short line with the original text and the error, so the export matches what the page showed.

### Markdown

The browser downloads `verses.md`. No sign-in. The file is UTF-8. Each result is a paragraph. A last line names the translation or translations used.

### Google Doc

The page has a Save to Google Doc button. The user signs in with Google. The server creates a new Doc in that user’s Drive, writes the same paragraphs, and shows a link to the Doc.

Google setup the owner must do once:

- A Google Cloud project with the Google Docs API enabled.
- An OAuth client for a web app, with the site’s URL as an authorized origin and redirect.
- The consent screen asks only for `https://www.googleapis.com/auth/drive.file`. That scope lets the app create and edit the Docs it creates. It does not let the app read the rest of the user’s Drive.

What the user does: click Save to Google Doc, sign in if asked, and approve that one permission. The app stores the sign-in only for that browser session. It does not keep a Google password.

Creating the Doc is two Google calls: create an empty document, then insert the text. The title is `Bible verses` plus the date.

## Deployment

Before the first deploy, all of the following are true:

- `KRV.SQLite3` and `ESV.SQLite3` are uploaded unchanged to a private S3 bucket, for example `s3://<bucket>/bible/KRV.SQLite3` and `s3://<bucket>/bible/ESV.SQLite3`.
- The App Runner service role can read those two objects and nothing else in the bucket.
- The container, on startup, downloads both objects to local disk, checks that each file opens and that `bible` has 66 books, and refuses to serve if either check fails.
- The service has a public HTTPS URL only if the access decision below is settled. Until then the default is a URL that is not shared.
- If Google Doc export is included in the first version, the OAuth client ID and client secret are set on the service, and the deployed URL is registered on that client.
- The page that shows ESV text includes the ESV copyright notice, and the page that shows KRV text includes a KRV copyright line. Public posting of either translation waits on the rights question below.

The app reads SQLite with ordinary read-only queries: `SELECT verse, content FROM bible WHERE book = ? AND chapter = ? AND verse BETWEEN ? AND ? ORDER BY verse`. It does not write to either file.

## Open questions

Each item has a default. The build can follow the default unless Daniel chooses otherwise.

1. **Who can open the site?** Default: keep the deployed URL private to Daniel, with App Runner access limited or the URL unlisted, until he says it should be public. A public page needs the copyright notices and a check that quoting these translations is allowed.

2. **Include Google Doc export in the first version?** Default: yes, with the `drive.file` sign-in above. Markdown download ships either way. If Google Cloud setup should wait, the first version can ship with Markdown only and add the Doc button later.

3. **Verse numbers inside a range?** Default: yes, prefix each verse with `(1)`, `(2)`, and so on. A single verse has no such prefix, because the trailing citation already names it.

4. **Whole chapters, such as `John 1`?** Default: reject them with a short error. The request asked for verse references and ranges.

5. **Ranges that cross chapters, such as `John 1:1-2:3`?** Default: reject them. Same-chapter ranges, including `John 1:1 ~ 12`, are enough for the stated examples.

6. **Poetry line breaks?** Default: join ESV poetry into one paragraph per verse, on the page and in both exports.

7. **ESV section headings and `Selah`?** Default: keep those words in the verse text after the tags are removed.

8. **Where the new app lives?** Default: a new project of its own, separate from the old gobible files, so the old command-line tool stays untouched.
