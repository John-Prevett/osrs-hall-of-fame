This project scrapes a 31 day calender from the wise old man api end points and formats them in a hall of fame format listing the top three player of each category and skips any categories that have zero entries. It then posts it to discord using discord webhooks. It uses secret keys and wise old man group id's to pull the entire clan data at the start of every month for the previous months data.

It has a hard coded list at time of building. But will fetch the live list from wise old mans open source data to account for any new bosses added in the future.
