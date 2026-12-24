export const sections = {
 overview:{title:'Overview',icon:'layout-dashboard',group:'Workspace',description:'Your central view of the Google Search ecosystem.'},
 algorithms:{title:'Algorithm updates',icon:'activity',group:'Monitor',description:'Confirmed ranking announcements, rollout status and historical updates.'},
 search:{title:'Search updates',icon:'search-check',group:'Monitor',topic:'Search',description:'Track Google Search features, appearances and search experience changes.'},
 ai:{title:'AI Search',icon:'sparkles',group:'Monitor',topic:'AI Search',description:'AI Overviews, AI Mode, generative Search, and clearly labeled AI-tagged measurement releases.'},
 technical:{title:'Technical SEO',icon:'code-xml',group:'Monitor',topic:'Technical SEO',description:'Crawling, indexing, structured data and other technical Google guidance.'},
 content:{title:'Content & policy',icon:'file-check',group:'Monitor',topic:'Content & Policy',description:'Google content guidelines, policies and content quality developments.'},
 local:{title:'Local SEO',icon:'map-pin',group:'Monitor',topic:'Local SEO',description:'Official updates relevant to local search and business visibility.'},
 marketing:{title:'Marketing brief',icon:'chart-no-axes-combined',group:'Marketing',description:'Official measurement, paid-media and relevant digital-marketing news, separately labeled from organic SEO.'},
 documentation:{title:'Documentation',icon:'book-open-check',group:'Monitor',description:'Published changes in the official Search Central documentation changelog.'},
 tools:{title:'Tools directory',icon:'wrench',group:'Resources',description:'Free tools for investigating Google Search performance and website health.'},
 knowledge:{title:'Knowledge hub',icon:'graduation-cap',group:'Resources',description:'Build your SEO knowledge with a searchable glossary and official learning resources.'},
 history:{title:'Update history',icon:'history',group:'Resources',description:'Browse the complete archive of collected updates by topic, source and date.'},
 notifications:{title:'Notifications',icon:'bell',group:'System',description:'Keep track of recent announcements and changes. Read status is saved on this device.'},
 sources:{title:'Sources & monitoring',icon:'radio-tower',group:'System',description:'Audit monitoring coverage, source health and the freshness of your collected records.'},
 settings:{title:'Settings',icon:'settings',group:'System',description:'Personalize your local reading experience and manage data preferences.'}
};
export const sourceNames={status:'Search Status Dashboard',blog:'Search Central Blog',docs:'Search documentation changelog',docs_feed:'Search documentation supplementary cross-check',google_search:'Google Search product news',maps:'Google Maps product news',small_business:'Google small business news',gbp:'Business Profile API updates',analytics:'Google Analytics releases',analytics_archive:'Google Analytics release archive',ads:'Google Ads announcements',ads_news:'Google Ads & commerce news',gtm:'Tag Manager server-side releases',merchant_reports:'Merchant Reports API releases'};
export const channels=['Organic SEO','Measurement','Paid media','Digital marketing'];
export const types={algorithm:'Algorithm',announcement:'Announcement',documentation:'Documentation',incident:'Service incident'};
export const topicSections={'Algorithm':'algorithms','Search':'search','AI Search':'ai','Technical SEO':'technical','Content & Policy':'content','Local SEO':'local','Tools':'tools','Paid media':'marketing','Measurement':'marketing','Digital marketing':'marketing'};
export const topics=Object.keys(topicSections);
export const toolDirectory=[
 ['Google Search Console','search','Search visibility','Monitor indexing, organic performance and search enhancements.','https://search.google.com/search-console'],
 ['Google Analytics','chart-no-axes-combined','Analytics','Measure engagement and understand traffic acquisition.','https://analytics.google.com/'],
 ['PageSpeed Insights','gauge','Performance','Review real-user performance and lab diagnostics.','https://pagespeed.web.dev/'],
 ['Lighthouse','lightbulb','Performance','Audit a page for accessibility, performance and best practices.','https://developer.chrome.com/docs/lighthouse/overview/'],
 ['Google Trends','trending-up','Research','Explore relative search interest over time.','https://trends.google.com/trends/'],
 ['Rich Results Test','scan-search','Structured data','Check Google-supported structured data eligibility.','https://search.google.com/test/rich-results'],
 ['Schema Markup Validator','braces','Structured data','Validate general Schema.org markup syntax.','https://validator.schema.org/'],
 ['URL Inspection','scan-line','Indexing','Inspect a URL in a verified Search Console property.','https://support.google.com/webmasters/answer/9012289'],
 ['Chrome DevTools','terminal-square','Development','Inspect web pages, network requests and rendering.','https://developer.chrome.com/docs/devtools/'],
 ['Google Business Profile','store','Local SEO','Manage a business presence across Google.','https://www.google.com/business/']
];
export const glossary=[
 ['Crawling','Technical SEO','The process of discovering and fetching pages so a search engine can understand their content.','https://developers.google.com/search/docs/crawling-indexing/overview'],
 ['Indexing','Technical SEO','Processing and storing information about pages so eligible content can appear in search results.','https://developers.google.com/search/docs/crawling-indexing/overview'],
 ['Canonical URL','Technical SEO','The representative URL selected from duplicate or similar pages.','https://developers.google.com/search/docs/crawling-indexing/canonicalization'],
 ['Robots.txt','Technical SEO','A file that communicates crawling rules to supporting crawlers; it is not an indexing removal guarantee.','https://developers.google.com/search/docs/crawling-indexing/robots/intro'],
 ['XML sitemap','Technical SEO','A file listing important URLs that helps search engines discover content.','https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview'],
 ['Core Web Vitals','Technical SEO','User experience metrics for loading, responsiveness and visual stability.','https://developers.google.com/search/docs/appearance/core-web-vitals'],
 ['Structured data','Technical SEO','Machine-readable markup that describes page content and may enable supported search experiences.','https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data'],
 ['Hreflang','Technical SEO','Annotations that help Google identify language and regional variants of pages.','https://developers.google.com/search/docs/specialty/international/localized-versions'],
 ['JavaScript SEO','Technical SEO','Making JavaScript-driven content discoverable, renderable and interpretable for search engines.','https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics'],
 ['Core update','Algorithm','Broad changes to Google’s ranking systems, rather than a change aimed at a specific website.','https://developers.google.com/search/docs/appearance/core-updates'],
 ['Spam policies','Content & Policy','Rules describing practices that can lead to reduced visibility or removal from Search.','https://developers.google.com/search/docs/essentials/spam-policies'],
 ['E-E-A-T','Content & Policy','Experience, expertise, authoritativeness and trustworthiness are concepts used to evaluate content quality.','https://developers.google.com/search/docs/fundamentals/creating-helpful-content'],
 ['Helpful content','Content & Policy','Content created primarily for people, with a clear purpose and useful information.','https://developers.google.com/search/docs/fundamentals/creating-helpful-content'],
 ['Title link','On-page SEO','The clickable title shown for a Search result; Google can generate it from several page signals.','https://developers.google.com/search/docs/appearance/title-link'],
 ['Snippet','On-page SEO','A descriptive preview of a Search result chosen by Google, often from the page content.','https://developers.google.com/search/docs/appearance/snippet'],
 ['Internal links','On-page SEO','Links between pages on the same site that aid navigation and discovery.','https://developers.google.com/search/docs/crawling-indexing/links-crawlable'],
 ['Backlinks','Off-page SEO','Links to a site from other websites; manipulative link practices can violate Google’s spam policies.','https://developers.google.com/search/docs/essentials/spam-policies'],
 ['Business Profile','Local SEO','A way for eligible businesses to manage their information on Google Search and Maps.','https://support.google.com/business/'],
 ['Local ranking','Local SEO','Local results are influenced by relevance, distance and prominence.','https://support.google.com/business/answer/7091'],
 ['AI Overviews','AI Search','AI-generated summaries in Google Search that can include links to supporting web resources.','https://support.google.com/websearch/answer/14901683'],
 ['AI Mode','AI Search','A Google Search experience for asking complex questions and following up conversationally.','https://support.google.com/websearch/'],
 ['Search Essentials','Beginner','Google’s core eligibility, technical and spam-policy guidance for appearing in Search.','https://developers.google.com/search/docs/essentials'],
 ['SEO Starter Guide','Beginner','An introduction to making website content easier for people and search engines to discover.','https://developers.google.com/search/docs/fundamentals/seo-starter-guide']
];
