# SPDX-License-Identifier: Apache-2.0
# Modified for this distribution: retained only the date formatting helper.
from datetime import datetime


def format_date(date: str) -> str:
    date = [int(s) for s in date.split("/")]
    renewal_date = datetime(date[0], date[1], date[2])
    formatted_time = renewal_date.strftime("%b. %d, %Y")
    return formatted_time
