# CallHistoryDB quick reference

Path: `~/Library/Application Support/CallHistoryDB/CallHistory.storedata`

Main table `ZCALLRECORD`; useful columns:

- `ZDATE` — Apple epoch (add 978307200).
- `ZDURATION` — seconds; 0 usually means never connected.
- `ZORIGINATED` — 1 = outgoing leg, 0 = incoming. On Continuity-relayed calls this
  can record the Mac's leg, so it does not always prove who dialed; note that
  ambiguity when the user asks about an incoming call.
- `ZANSWERED` / `ZDISCONNECTED_CAUSE` — only reliable for received calls in
  observed data; do not use them to judge whether an outgoing call was answered —
  use duration instead.
- `ZCALLTYPE` — 1 = phone, 16 = FaceTime audio/video.
- `ZNAME`, `ZLOCATION`, `ZSERVICE_PROVIDER` — sometimes populated.

Participant join:

```sql
SELECT r.ZDATE, r.ZDURATION, r.ZORIGINATED, group_concat(h.ZVALUE, ',')
FROM ZCALLRECORD r
LEFT JOIN Z_2REMOTEPARTICIPANTHANDLES j ON j.Z_2REMOTEPARTICIPANTCALLS = r.Z_PK
LEFT JOIN ZHANDLE h ON h.Z_PK = j.Z_4REMOTEPARTICIPANTHANDLES
GROUP BY r.Z_PK ORDER BY r.ZDATE DESC
```

Numbers arrive in mixed formats (`+1555…`, bare 10-digit); match both forms when
searching for one number across history.
