# System design interview problems

[Handbook](../README.md) · [All 45 planned problems](../ROADMAP.md) · [45-minute framework](../10-interview-framework/README.md) · [Scoring rubric](../10-interview-framework/scorecard.md)

**30 of 45 problems published** · [Easy](#easy) · [Medium](#medium) · [Follow-up questions](#follow-up-questions)

Pick a prompt, start a 45-minute timer and draw the design before opening the answer. At minute 25 introduce the failure. At minute 33 change one constraint. Use the last two minutes to state your recommendation and its cost.

## Easy

| Problem | Opening prompt | Failure to introduce | Worked solution and exercise |
| --- | --- | --- | --- |
| 01 | Design a short-link service for printed retail campaigns. | The owner revokes a viral link while an edge is disconnected. | [URL shortener](short-links.md) · [SQLite and cache exercise](short_links_lab.py) |
| 02 | Design product suggestions for a multilingual search bar. | A global removal arrives between hourly ranking builds. | [Search autocomplete](autocomplete.md) · [Prefix exercise](autocomplete_lab.py) |
| 03 | Retire a host with open streams in five minutes. | A proxy sends new work through an old connection. | [Load balancer](load-balancer.md) · [Drain exercise](drain_lab.py) |
| 04 | Deliver a viral video through 120 edge locations. | A regional shield fails during synchronized expiry. | [CDN](cdn.md) · [Origin exercise](origin_lab.py) |
| 05 | Allocate the last parking space across two entrances. | Both lanes lose contact with the garage controller. | [Parking garage](parking-garage.md) · [Admission exercise](parking_lab.py) |
| 06 | Sell a drink through an unattended machine. | Power fails between payment and proof of delivery. | [Vending machine](vending-machine.md) · [Recovery exercise](vending_lab.py) |
| 07 | Move a range while writes continue. | A delayed copy restores a deleted value. | [Distributed key-value store](key-value-store.md) · [Migration exercise](range_lab.py) |
| 08 | Protect checkout during a traffic surge. | The owner fails as the hottest key expires. | [Distributed cache](distributed-cache.md) · [Refill exercise](refill_lab.py) |
| 09 | Sign out a lost phone across regions within 60 seconds. | One gateway misses every revocation event. | [Authentication](authentication.md) · [Revocation exercise](revocation_lab.py) |
| 10 | Send ₹750 between two banks. | The payer times out after the recipient receives a credit. | [UPI-style transfers](upi-transfers.md) · [Reconciliation exercise](transfer_lab.py) |

## Medium

| Problem | Opening prompt | Failure to introduce | Worked solution and exercise |
| --- | --- | --- | --- |
| 11 | Synchronize a week of messages across two devices. | A read receipt arrives before the laptop receives its backlog. | [WhatsApp-style chat](whatsapp-chat.md) · [Sync exercise](chat_lab.py) |
| 12 | Reconcile offline music playback after a downgrade. | Events arrive twice after the reporting period closes. | [Spotify-style audio](spotify-audio.md) · [Playback exercise](playback_lab.py) |
| 13 | Withdraw access to a private photo. | A cached thumbnail still loads after the follower is removed. | [Instagram-style photos](instagram-photos.md) · [Privacy exercise](photo_lab.py) |
| 14 | Send transactional and promotional notifications. | A provider accepts a send but its reply disappears. | [Notifications](notifications.md) · [Delivery exercise](notification_lab.py) |
| 15 | Publish a daily report once despite worker failure. | The old worker resumes after another worker takes over. | [Job scheduler](job-scheduler.md) · [Scheduler exercise](scheduler_lab.py) |
| 16 | Match two people who like each other concurrently. | A block overtakes a delayed match event. | [Tinder-style matching](tinder-matching.md) · [Matching exercise](matching_lab.py) |
| 17 | Apply an audience change to a personalized feed. | A reshare still exposes the original post on page two. | [Facebook-style feed](facebook-feed.md) · [Visibility exercise](feed_lab.py) |
| 18 | Keep a following timeline fresh during a broadcast. | A celebrity post overwhelms the distribution queue. | [Twitter-style timeline](twitter-timeline.md) · [Fanout exercise](timeline_lab.py) |
| 19 | Keep voting responsive during a breaking story. | The score processor falls behind and replays votes out of order. | [Reddit-style communities](reddit-communities.md) · [Vote exercise](vote_lab.py) |
| 20 | Launch a regional video premiere. | Ten times the forecast audience presses Play. | [Netflix-style streaming](netflix-streaming.md) · [Premiere exercise](premiere_lab.py) |
| 21 | Resume a failed video transcode. | The worker disappears after writing the final segment. | [YouTube-style video](youtube-video.md) · [Transcode exercise](transcode_lab.py) |
| 22 | Remove a page from distributed search results. | A restored shard still serves an old snippet. | [Web search](web-search.md) · [Removal exercise](search_lab.py) |
| 23 | Preserve a basket price across a promotion change. | The shopper submits twice and the payment response disappears. | [Amazon-style commerce](amazon-commerce.md) · [Checkout exercise](checkout_lab.py) |
| 24 | Start the next short video quickly on a constrained connection. | The feed changes during a speculative download. | [TikTok-style video](tiktok-video.md) · [Prefetch exercise](prefetch_lab.py) |
| 25 | Keep smaller stores selling during a major launch. | The largest store doubles its database connection time. | [Shopify-style commerce](shopify-commerce.md) · [Isolation exercise](tenant_lab.py) |
| 26 | Book a rental across local date boundaries. | An old cancellation arrives after another guest books the same nights. | [Airbnb-style rentals](airbnb-rentals.md) · [Calendar exercise](calendar_lab.py) |
| 27 | Enforce a global API quota across three regions. | An isolated region still owns unused capacity. | [Distributed rate limiter](rate-limiter.md) · [Quota exercise](quota_lab.py) |
| 28 | Expand a partitioned log while preserving customer order. | A new partition delivers a cancellation before the original order. | [Kafka-style messaging](kafka-messaging.md) · [Ordering exercise](partition_lab.py) |
| 29 | Sell the last seat on a flight. | Bank authorization arrives after the hold expires. | [Flight reservations](flight-reservations.md) · [Seat exercise](flight_lab.py) |
| 30 | Preserve a candidate's draft through a runtime restart. | The workspace commits an edit but the reply disappears. | [Online code editor](online-editor.md) · [Draft recovery exercise](editor_lab.py) |

## Follow-up questions

**Follow-up for problems 01–02.** The product owner changes the removal deadline from seconds to immediate enforcement. Identify which previously local decision now needs coordination, which clients can still use stale data and what availability the business would give up.

**Follow-up for problems 03–04.** A control-plane partition lasts ten minutes. Which local decisions remain safe, which require a deadline and how would you measure the customer impact?

**Follow-up for problems 05–06.** A physical action may have succeeded just before a crash. Which evidence allows you to release capacity, return money or retry the action?

**Follow-up for problems 07–08.** Half the clients retain an obsolete routing map. Where must the old owner refuse work, and when can duplicate work be tolerated?

**Follow-up for problems 09–10.** A regional service cannot reach the authority. Which decisions expire locally, and which outcomes must remain unresolved until new evidence arrives?

**Follow-up for problems 11–12.** The device returns with a backup older than the retention window. Which facts can you recover, and how will you make incomplete history visible?

**Follow-up for problems 13–14.** A customer withdraws permission while work is in flight. Which actions can still be stopped, and which have already crossed a boundary you cannot control?

**Follow-up for problems 15–16.** A database commit succeeds but its reply disappears. What can a retry recover, and which downstream actions need their own duplicate protection?

**Follow-up for problems 17–18.** A reader opens an old cursor after a privacy change and a switch from push to pull. Which parts of the original page plan can the service still honor?

**Follow-up for problems 19–20.** A queue drains after a capacity increase. Which customer-visible metric would prove recovery, and where could the next bottleneck appear?

**Follow-up for problems 21–22.** A delayed worker finishes after the source has changed. Which version checks prevent it from republishing obsolete content?

**Follow-up for problems 23–24.** The server changes its recommendation or price while a customer acts. What must remain stable, and which work can the system discard?

**Follow-up for problems 25–26.** A delayed operation targets a resource reassigned to a new owner. Where should the system check ownership before making a change?

**Follow-up for problems 27–28.** A former owner resumes after a network split. What evidence lets the replacement safely spend capacity or publish the next event?

**Follow-up for problems 29–30.** A delayed response arrives after the resource has changed hands. Which receipt can recover the original decision without overwriting newer work?
