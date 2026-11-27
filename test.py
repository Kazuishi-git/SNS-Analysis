from datetime import datetime
from zoneinfo import ZoneInfo

from src.collect.models import Event
from src.collect.x_posts import XPostCollector





QUERY = (
    '(シャネル OR CHANEL) '
    '(リップ OR 口紅 OR ココボーム OR ルージュ OR ボーム OR 新作) '
    'lang:ja -is:retweet'
)

JST = ZoneInfo("Asia/Tokyo")

event = Event(
    event_id="CHANEL_rouge_coco_baume_test2",
    query=QUERY,
    start_time=datetime(2026, 7, 10, 0, 0, tzinfo=JST),
    end_time=datetime(2026, 7, 11, 0, 0, tzinfo=JST),
    max_tweet=50,
)

collector = XPostCollector()
collector.collect(event)