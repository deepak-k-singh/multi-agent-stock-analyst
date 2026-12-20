from app.services.data_validation import validate_stock_data


def test_valid_stock_data():
    data = [{
        "date": "2026-11-11",
        "open": 100,
        "high": 110,
        "low": 95,
        "close": 105,
        "volume": 1000
    }]

    result = validate_stock_data(data)

    assert result["valid"] is True
    assert result["valid_records"] == 1
    assert result["errors"] == []


def test_invalid_stock_data():
    data = [{
        "date": "2026-11-11",
        "open": 100,
        "high": 90,
        "low": 95,
        "close": 105,
        "volume": 1000
    }]

    result = validate_stock_data(data)

    assert result["valid"] is False
    assert result["valid_records"] == 0
    assert len(result["errors"]) > 0


def test_empty_stock_data():
    result = validate_stock_data([])

    assert result["valid"] is False
    assert "Stock data is empty." in result["errors"]


def test_missing_column():
    data = [{
        "date": "2026-11-11",
        "open": 100,
        "high": 110,
        "low": 90,
        "close": 105
    }]

    result = validate_stock_data(data)

    assert result["valid"] is False
    assert any("Missing columns" in error for error in result["errors"])


def test_invalid_date():
    data = [{
        "date": "invalid-date",
        "open": 100,
        "high": 110,
        "low": 90,
        "close": 105,
        "volume": 1000
    }]

    result = validate_stock_data(data)

    assert result["valid"] is False
    assert "Invalid date values detected." in result["errors"]


def test_negative_volume():
    data = [{
        "date": "2026-11-11",
        "open": 100,
        "high": 110,
        "low": 90,
        "close": 105,
        "volume": -100
    }]

    result = validate_stock_data(data)

    assert result["valid"] is False
    assert "Negative trading volume detected." in result["errors"]


def test_infinite_price():
    data = [{
        "date": "2026-11-11",
        "open": 100,
        "high": float("inf"),
        "low": 90,
        "close": 105,
        "volume": 1000
    }]

    result = validate_stock_data(data)

    assert result["valid"] is False
    assert "Infinite numeric values detected." in result["errors"]


def test_duplicate_dates():
    data = [
        {
            "date": "2026-11-11",
            "open": 100,
            "high": 110,
            "low": 90,
            "close": 105,
            "volume": 1000
        },
        {
            "date": "2026-11-11",
            "open": 105,
            "high": 115,
            "low": 100,
            "close": 110,
            "volume": 1200
        }
    ]

    result = validate_stock_data(data)

    assert result["valid"] is False
    assert "Duplicate dates detected." in result["errors"]
