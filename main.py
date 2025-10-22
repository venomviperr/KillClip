import asyncio
import logging
from bot import DiscordClippingBot

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def main():
    """Main entry point for the Discord clipping bot."""
    bot = DiscordClippingBot()
    bot.run()

if __name__ == "__main__":
    main()
