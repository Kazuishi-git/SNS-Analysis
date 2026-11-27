from datetime import datetime
from zoneinfo import ZoneInfo

from src.collect.models import Event
from src.collect.x_posts import XPostCollector





QUERY = (
    '(シャネル OR CHANEL) '
    '(リップ OR 新作) '
    'lang:ja -is:retweet'
)

JST = ZoneInfo("Asia/Tokyo")

event = Event(
    event_id="CHANEL_rouge_coco_baume",
    query=QUERY,
    start_time=datetime(2026, 7, 5, 0, 0, tzinfo=JST),
    end_time=datetime(2026, 7, 6, 0, 0, tzinfo=JST),
    max_tweet=500,
)

collector = XPostCollector()
collector.collect(event)