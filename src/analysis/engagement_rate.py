""" Calculate engagement rates using follower counts."""

import pandas as pd

from src.utils.config import RAW_DATA_DIR, RESULT_DIR


OUTPUT_DIR = RESULT_DIR / "influencer"


def load_posts() -> pd.DataFrame:

    """ Load and combine all post CSV files."""
    csv_files = sorted(RAW_DATA_DIR.glob("*.csv"))

    if not csv_files:
        raise FileNotFoundError("No post CSV files found.")

    dataframes = [pd.read_csv(file) for file in csv_files]

    posts = pd.concat(dataframes, ignore_index=True)

    # Remove duplicated posts if they exist.
    posts = posts.drop_duplicates(subset="tweet_id")

    return posts


def load_users() -> pd.DataFrame:

    """ Load user information."""
    user_file = RAW_DATA_DIR / "users" / "users.csv"

    if not user_file.exists():
        raise FileNotFoundError("users.csv not found.")

    users = pd.read_csv(user_file)

    # Ensure each user appears only once.
    users = users.drop_duplicates(subset="author_id")

    return users


def merge_posts_and_users(
    posts: pd.DataFrame,
    users: pd.DataFrame,
    ) -> pd.DataFrame:

    """ Merge post data with follower counts."""
    merged = posts.merge(
        users[["author_id", "followers_count"]],
        on="author_id",
        how="left",
        validate="many_to_one",
        indicator=True,
    )

    return merged

def analyze_reaction_distribution(posts: pd.DataFrame) -> pd.DataFrame:
    """ Analyze the distribution of each reaction type. """

    reaction_columns = [
        "likes",
        "retweets",
        "replies",
        "quotes"
    ]

    # 基本統計量をまとめて計算,describe() pandasのメソッド
    distribution = posts[reaction_columns].describe(
        percentiles=[0.50, 0.75, 0.90, 0.95, 0.99]
    ).T

    # Calculate the proportion of posts with zero reactions
    distribution["zero_count"] = (
        # eq(0)で各値が0かどうか判定、.sun()で0件の投稿数を集計
        posts[reaction_columns].eq(0).sum()
    )

    distribution["zero_ratio"] = (
        distribution["zero_count"] / len(posts) * 100
    )

    return distribution


def calculate_post_er(posts: pd.DataFrame) -> pd.DataFrame:
    """ Calculate engagement rate for each reaction type. """
    result = posts.copy()

    engagement_columns = {
            "likes": "like_er",
            "retweets": "retweet_er",
            "replies": "reply_er",
            "quotes": "quote_er"
        }

    # フォロワー数が０または欠損している投稿はengagement_rateを計算しない
    valid_followers = (
        result["followers_count"].notna() & (result["followers_count"] > 0)
    )


    for column, er_columns in engagement_columns.items():
        result[er_columns] = float("nan")

        valid_rows = valid_followers & result[column].notna()

        result.loc[valid_rows, er_columns] = (
            result.loc[valid_rows, column]
            / result.loc[valid_rows, "followers_count"]
            * 100
        )


    # トータルERの計算
    result["engagement_count"] = result[
        list(engagement_columns.keys())
    ].sum(axis=1, min_count=4)

    # 総合ER
    result["er"] = float("nan")

    valid_rows = valid_followers & result["engagement_count"].notna()

    result.loc[valid_followers, "er"] = (
        result.loc[valid_rows, "engagement_count"] 
        / result.loc[valid_rows, "followers_count"]
        * 100
    )

    return result

def aggregate_user_er(posts: pd.DataFrame) -> pd.DataFrame:
    """ Aggregate engagement metrics by user."""
    valid_posts = posts.dropna(subset=["er"])

    user_summary = (
        valid_posts.groupby("author_id")
        .agg(
            followers_count=("followers_count", "first"),
            post_count=("tweet_id", "count"),

            avg_er=("er", "mean"),
            median_er=("er", "median"),

            avg_like_er=("like_er", "mean"),
            median_like_er=("like_er", "median"),

            avg_retweet_er=("retweet_er", "mean"),
            median_retweet_er=("retweet_er", "median"),

            avg_reply_er=("reply_er", "mean"),
            median_reply_er=("reply_er", "median"),

            avg_quote_er=("quote_er", "mean"),
            median_quote_er=("quote_er", "median"),

            avg_likes=("likes", "mean"),
            median_likes=("likes", "median"),

            avg_retweets=("retweets", "mean"),
            median_retweets=("retweets", "median"),

            total_engagement=("engagement_count", "sum"),
        )
        .reset_index()
    )

    return user_summary


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    posts = load_posts()
    users = load_users()

    merged = merge_posts_and_users(posts, users)

    # 投稿単位のEngagementRateを計算
    post_er = calculate_post_er(merged)

    # ユーザ単位に集計
    user_er = aggregate_user_er(post_er)

    #結果の保存　
    post_er.to_csv(
        OUTPUT_DIR / "post_engagement_rate.csv",
        index=False,
        encoding="utf-8-sig",
    )

    user_er.to_csv(
        OUTPUT_DIR / "user_engagement_rate.csv",
        index=False,
        encoding="utf-8-sig",
    )

    matched = merged["_merge"] == "both"
    valid_followers = merged["followers_count"].notna()

    print(f"Total posts: {len(posts)}")
    print(f"Posts with valid ER: {post_er['er'].notna().sum()}")
    print(f"Users with valid ER: {user_er['author_id'].nunique()}")
    print(f"Average ER: {post_er['er'].mean():.4f}%")
    print(f"Median ER: {post_er['er'].median():.4f}%")

    # 反応指標の分布を分析
    reaction_distribution = analyze_reaction_distribution(posts)
    
    reaction_distribution.to_csv(
        OUTPUT_DIR / "reaction_distribution.csv",
        encoding="utf-8-sig"
    )
    
    print("\nReaction Distribution:")
    print(reaction_distribution.to_string())



if __name__ == "__main__":
    main()