""" Test engagement rate calculations. """

import pandas as pd
import pytest

import src.analysis.engagement_rate as engagement_rate

from src.analysis.engagement_rate import (
    calculate_post_er,
    aggregate_user_er,
    load_posts,
    load_users,
    merge_posts_and_users,
    analyze_reaction_distribution,
)



@pytest.fixture
def sample_posts():
    """ Create sample post data for testing. """

    return pd.DataFrame({
        "tweet_id": ["1", "2", "3"],
        "author_id": ["user1", "user2", "user3"],
        "likes": [100, 50, 30],
        "retweets": [20, 10, 5],
        "replies": [10, 5, 2],
        "quotes": [5, 5, 3],
        "followers_count": [1000, 500, 0],
    })

@pytest.fixture
def sample_user_posts():
    posts = pd.DataFrame({
        "tweet_id": ["1", "2", "3", "4"],
        "author_id": ["user1", "user1", "user2", "user2"],
        "likes": [100, 200, 50, 150],
        "retweets": [20, 40, 10, 30],
        "replies": [10, 20, 5, 15],
        "quotes": [5, 10, 5, 15],
        "followers_count": [1000, 1000, 500, 500]
    })

    return calculate_post_er(posts)

def test_calculate_reaction_er(sample_posts):
    """ Calculate ER for each reaction type correctly. """

    result = calculate_post_er(sample_posts)

    assert result.loc[0, "like_er"] == pytest.approx(10.0)
    assert result.loc[0, "retweet_er"] == pytest.approx(2.0)
    assert result.loc[0, "reply_er"] == pytest.approx(1.0)
    assert result.loc[0, "quote_er"] == pytest.approx(0.5)


def test_calculate_total_er(sample_posts):
    """ Calculate total engagement rate correctly. """

    result = calculate_post_er(sample_posts)

    assert result.loc[0, "engagement_count"] == 135
    assert result.loc[0, "er"] == pytest.approx(13.5)


def test_zero_followers_returns_nan(sample_posts):
    """ Test that zero followers result in NaN ER """

    result = calculate_post_er(sample_posts)

    er_columns = [
       "like_er",
       "retweet_er",
       "reply_er",
       "quote_er",
       "er"
    ]

    for column in er_columns:
        assert pd.isna(result.loc[2, column])



def test_missing_followers_returns_nan(sample_posts):
    """ Return NaN when follower count is missing. """

    sample_posts.loc[1, "followers_count"] = float("nan")
    result = calculate_post_er(sample_posts)

    er_columns = [
        "like_er",
        "retweet_er",
        "reply_er",
        "quote_er",
        "er"
    ]
    
    for column in er_columns:
        assert pd.isna(result.loc[1, column])

def test_missing_reaction_returns_nan_for_that_reaction(sample_posts):
    """ Test missing reaction values are not treated as zero. """
    sample_posts.loc[0, "likes"] = float("nan")
    result = calculate_post_er(sample_posts)

    assert pd.isna(result.loc[0, "like_er"])
    assert result.loc[0, "retweet_er"] == pytest.approx(2.0)
    assert result.loc[0, "reply_er"] == pytest.approx(1.0)
    assert result.loc[0, "quote_er"] == pytest.approx(0.5)

    assert pd.isna(result.loc[0, "engagement_count"])
    assert pd.isna(result.loc[0, "er"])
    


def test_input_dataframe_is_not_modified(sample_posts):
    """ Keep the original DataFrame unchanged. """

    original = sample_posts.copy(deep=True)

    calculate_post_er(sample_posts)

    pd.testing.assert_frame_equal(sample_posts, original)


def test_aggregate_user_er(sample_user_posts):
    """ Test user-level engagement aggregation. """
    result = aggregate_user_er(sample_user_posts)

    assert len(result) == 2
    assert result["author_id"].tolist() == ["user1", "user2"]


def test_aggregate_user_er_calculates_average(sample_user_posts):
    """ Test average ER calculation by user. """
    result = aggregate_user_er(sample_user_posts)

    user1 = result[result["author_id"] == "user1"].iloc[0]

    assert user1["avg_er"] == pytest.approx(20.25)
    assert user1["avg_like_er"] == pytest.approx(15.0)
    assert user1["avg_retweet_er"] == pytest.approx(3.0)
    assert user1["avg_reply_er"] == pytest.approx(1.5)
    assert user1["avg_quote_er"] == pytest.approx(0.75)


def test_aggregate_user_er_calculates_median(sample_user_posts):
    """ Test median ER calculation by user. """
    result = aggregate_user_er(sample_user_posts)

    user1 = result[result["author_id"] == "user1"].iloc[0]

    assert user1["median_er"] == pytest.approx(20.25)
    assert user1["median_like_er"] == pytest.approx(15.0)
    assert user1["median_retweet_er"] == pytest.approx(3.0)
    assert user1["median_reply_er"] == pytest.approx(1.5)
    assert user1["median_quote_er"] == pytest.approx(0.75)


def test_aggregate_user_er_counts_posts(sample_user_posts):
    """ Test post count and total engagement aggregation. """
    result = aggregate_user_er(sample_user_posts)

    user1 = result[result["author_id"] == "user1"].iloc[0]

    assert user1["post_count"] == 2
    assert user1["total_engagement"] == 405

def test_aggregate_user_er_excludes_invalid_posts():
    """ Test that posts with invalid ER are excluded from aggregation. """

    posts = pd.DataFrame({
        "tweet_id": ["1", "2", "3"],
        "author_id": ["user1", "user1", "user2"],
        "likes": [100, 200, 50],
        "retweets": [20, 40, 10],
        "replies": [10, 20, 5],
        "quotes": [5, 10, 5],
        "followers_count": [1000, 0, 0],
    })

    calculated_posts = calculate_post_er(posts)
    result = aggregate_user_er(calculated_posts)

    assert result["author_id"].tolist() == ["user1"]

    user1 = result.iloc[0]

    assert user1["post_count"] == 1
    assert user1["avg_er"] == pytest.approx(13.5)
    assert user1["total_engagement"] == 135



# (2)
def test_load_posts_reads_and_combines_csv_files(tmp_path, monkeypatch):
    """ Test loading and combining multiple post CSV files. """

    posts_dir = tmp_path / "raw"
    posts_dir.mkdir()

    df1 = pd.DataFrame({
        "tweet_id": ["1", "2"],
        "author_id": ["user1", "user2"],
    })

    df2 = pd.DataFrame({
        "tweet_id": ["2", "3"],
        "author_id": ["user2", "user3"],
    })

    df1.to_csv(posts_dir / "posts_1.csv", index=False)
    df2.to_csv(posts_dir / "posts_2.csv", index=False)

    monkeypatch.setattr(engagement_rate, "RAW_DATA_DIR", posts_dir)

    result = load_posts()

    assert len(result) == 3
    assert result["tweet_id"].tolist() == [1, 2, 3]
    assert result["tweet_id"].is_unique


def test_load_posts_raises_error_when_no_csv_files(tmp_path, monkeypatch):
    """ Test error when no post CSV files exist. """

    monkeypatch.setattr(engagement_rate, "RAW_DATA_DIR", tmp_path)

    with pytest.raises(FileNotFoundError, match="No post CSV files found"):
        load_posts()



def test_load_users_reads_and_removes_duplicates(tmp_path, monkeypatch):
    """ Test loading user data and removing duplicate users. """

    users_dir = tmp_path / "users"
    users_dir.mkdir()

    users = pd.DataFrame({
        "author_id": ["user1", "user1", "user2"],
        "followers_count": [1000, 1000, 500],
    })

    users.to_csv(users_dir / "users.csv", index=False)

    monkeypatch.setattr(engagement_rate, "RAW_DATA_DIR", tmp_path)

    result = load_users()

    assert len(result) == 2
    assert result["author_id"].tolist() == ["user1", "user2"]
    assert result["author_id"].is_unique


def test_load_users_raises_error_when_file_does_not_exist(
    tmp_path, monkeypatch
):
    """ Test error when users.csv does not exist. """

    monkeypatch.setattr(engagement_rate, "RAW_DATA_DIR", tmp_path)

    with pytest.raises(FileNotFoundError, match="users.csv not found"):
        load_users()


def test_merge_posts_and_users():
    """ Test merging posts with user information. """

    posts = pd.DataFrame({
        "tweet_id": ["1", "2", "3"],
        "author_id": ["user1", "user2", "user3"],
    })

    users = pd.DataFrame({
        "author_id": ["user1", "user2"],
        "followers_count": [1000, 500],
    })

    result = merge_posts_and_users(posts, users)

    assert len(result) == 3

    assert result.loc[0, "followers_count"] == 1000
    assert result.loc[1, "followers_count"] == 500
    assert pd.isna(result.loc[2, "followers_count"])

    assert result["_merge"].tolist() == [
        "both",
        "both",
        "left_only",
    ]


def test_merge_posts_and_users_raises_error_for_duplicate_users():
    """ Test that duplicate user records raise a merge error. """

    posts = pd.DataFrame({
        "tweet_id": ["1"],
        "author_id": ["user1"],
    })

    users = pd.DataFrame({
        "author_id": ["user1", "user1"],
        "followers_count": [1000, 1000],
    })

    with pytest.raises(pd.errors.MergeError):
        merge_posts_and_users(posts, users)


# (3)
def test_analyze_reaction_distribution():
    """ Test reaction distribution statistics. """

    posts = pd.DataFrame({
        "likes": [0, 10, 20, 30],
        "retweets": [0, 0, 5, 10],
        "replies": [0, 1, 2, 3],
        "quotes": [0, 0, 0, 4],
    })

    result = analyze_reaction_distribution(posts)

    assert result.loc["likes", "count"] == 4
    assert result.loc["likes", "mean"] == pytest.approx(15.0)
    assert result.loc["likes", "50%"] == pytest.approx(15.0)
    assert result.loc["likes", "zero_count"] == 1
    assert result.loc["likes", "zero_ratio"] == pytest.approx(25.0)

    assert result.loc["retweets", "zero_count"] == 2
    assert result.loc["retweets", "zero_ratio"] == pytest.approx(50.0)

    assert result.loc["quotes", "zero_count"] == 3
    assert result.loc["quotes", "zero_ratio"] == pytest.approx(75.0)

def test_main_creates_output_files(tmp_path, monkeypatch, capsys):
    """ Test that main executes the analysis and creates output files. """

    output_dir = tmp_path / "influencer"

    posts = pd.DataFrame({
        "tweet_id": ["1", "2"],
        "author_id": ["user1", "user2"],
        "likes": [100, 50],
        "retweets": [20, 10],
        "replies": [10, 5],
        "quotes": [5, 5],
    })

    users = pd.DataFrame({
        "author_id": ["user1", "user2"],
        "followers_count": [1000, 500],
    })

    monkeypatch.setattr(engagement_rate, "OUTPUT_DIR", output_dir)
    monkeypatch.setattr(engagement_rate, "load_posts", lambda: posts)
    monkeypatch.setattr(engagement_rate, "load_users", lambda: users)

    engagement_rate.main()

    assert (output_dir / "post_engagement_rate.csv").exists()
    assert (output_dir / "user_engagement_rate.csv").exists()
    assert (output_dir / "reaction_distribution.csv").exists()

    post_result = pd.read_csv(output_dir / "post_engagement_rate.csv")
    user_result = pd.read_csv(output_dir / "user_engagement_rate.csv")
    distribution_result = pd.read_csv(
        output_dir / "reaction_distribution.csv",
        index_col=0,
    )

    assert len(post_result) == 2
    assert len(user_result) == 2
    assert "like_er" in post_result.columns
    assert "avg_er" in user_result.columns
    assert "zero_ratio" in distribution_result.columns

    captured = capsys.readouterr()
    assert "Total posts: 2" in captured.out
    assert "Reaction Distribution:" in captured.out