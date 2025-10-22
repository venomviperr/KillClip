import discord
from discord.ext import commands
import os
import asyncio
import aiohttp
import tempfile
import logging
from typing import Optional
from video_processor import VideoProcessor
from config import Config

# Set up logging
logger = logging.getLogger(__name__)

class DiscordClippingBot:
    def __init__(self):
        # Set up bot intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guild_messages = True
        
        self.bot = commands.Bot(command_prefix='!', intents=intents)
        self.video_processor = VideoProcessor()
        
        # Store allowed channels per guild (guild_id -> channel_id)
        self.allowed_channels = {}
        
        # Register event handlers
        self.setup_events()
        self.setup_commands()
    
    def is_allowed_channel(self, message):
        """Check if the message is in an allowed channel for this guild."""
        # If no channel is set for this guild, allow all channels
        if message.guild is None:
            return True
        
        guild_id = str(message.guild.id)
        if guild_id not in self.allowed_channels:
            return True
        
        # Check if the message is in the allowed channel
        allowed_channel_id = self.allowed_channels[guild_id]
        return str(message.channel.id) == allowed_channel_id
    
    def setup_events(self):
        """Set up bot event handlers."""
        
        @self.bot.event
        async def on_ready():
            logger.info(f'{self.bot.user} has connected to Discord!')
            logger.info(f'Bot is in {len(self.bot.guilds)} guilds')
        
        @self.bot.event
        async def on_message(message):
            # Don't respond to the bot's own messages
            if message.author == self.bot.user:
                return
            
            # Check if message has video attachments
            if message.attachments:
                # Check if bot is allowed to work in this channel
                if not self.is_allowed_channel(message):
                    # Process commands first (so !killclip works)
                    await self.bot.process_commands(message)
                    return
                
                for attachment in message.attachments:
                    if self.is_video_file(attachment.filename):
                        await self.process_video_attachment(message, attachment)
            
            # Process commands
            await self.bot.process_commands(message)
    
    def setup_commands(self):
        """Set up bot commands."""
        
        @self.bot.command(name='clip')
        async def clip_command(ctx, *, args=None):
            """Manual clipping command for videos."""
            if not ctx.message.attachments:
                await ctx.send("❌ Please attach a video file to clip!")
                return
            
            for attachment in ctx.message.attachments:
                if self.is_video_file(attachment.filename):
                    await self.process_video_attachment(ctx.message, attachment)
                else:
                    await ctx.send(f"❌ {attachment.filename} is not a supported video format!")
        
        @self.bot.command(name='purge')
        async def purge_command(ctx, amount: int = 10):
            """Delete a specified number of messages from the channel."""
            # Check if user has manage_messages permission
            if not ctx.author.guild_permissions.manage_messages:
                await ctx.send("❌ You need 'Manage Messages' permission to use this command!")
                return
            
            # Validate amount
            if amount < 1:
                await ctx.send("❌ Please specify a number greater than 0!")
                return
            
            if amount > 100:
                await ctx.send("❌ Cannot delete more than 100 messages at once!")
                return
            
            try:
                # Delete messages
                deleted = await ctx.channel.purge(limit=amount + 1)  # +1 to include the command message
                
                # Send confirmation message that will auto-delete
                confirm_msg = await ctx.send(f"🗑️ Deleted {len(deleted) - 1} messages!")
                
                # Auto-delete the confirmation message after 5 seconds
                await asyncio.sleep(5)
                try:
                    await confirm_msg.delete()
                except:
                    pass  # Message might already be deleted
                    
            except discord.Forbidden:
                await ctx.send("❌ I don't have permission to delete messages in this channel!")
            except discord.HTTPException as e:
                await ctx.send(f"❌ Error deleting messages: {str(e)}")
        
        @self.bot.command(name='killclip')
        async def killclip_command(ctx, action: Optional[str] = None):
            """Set or remove the allowed channel for the bot to work in."""
            # Only allow this command in guilds (not DMs)
            if ctx.guild is None:
                await ctx.send("❌ This command can only be used in a server!")
                return
            
            # Check if user has manage_channels permission
            if not ctx.author.guild_permissions.manage_channels:
                await ctx.send("❌ You need 'Manage Channels' permission to use this command!")
                return
            
            guild_id = str(ctx.guild.id)
            
            # If no action provided, show current setting
            if action is None:
                if guild_id in self.allowed_channels:
                    channel_id = self.allowed_channels[guild_id]
                    channel = ctx.guild.get_channel(int(channel_id))
                    if channel:
                        await ctx.send(f"🔒 Bot is currently locked to {channel.mention}")
                    else:
                        await ctx.send("🔒 Bot is locked to a channel that no longer exists. Use `!killclip channel` to set a new one.")
                else:
                    await ctx.send("🔓 Bot is not locked to any channel. Use `!killclip channel` to lock it to this channel.")
                return
            
            # Set this channel as the allowed channel
            if action.lower() == 'channel':
                self.allowed_channels[guild_id] = str(ctx.channel.id)
                await ctx.send(f"✅ Bot is now locked to {ctx.channel.mention}!\nIt will only process videos in this channel.")
                logger.info(f"Guild {ctx.guild.name} ({guild_id}) locked bot to channel {ctx.channel.name} ({ctx.channel.id})")
            
            # Remove channel lock
            elif action.lower() == 'reset':
                if guild_id in self.allowed_channels:
                    del self.allowed_channels[guild_id]
                    await ctx.send("🔓 Channel lock removed! Bot will now work in all channels.")
                    logger.info(f"Guild {ctx.guild.name} ({guild_id}) removed channel lock")
                else:
                    await ctx.send("ℹ️ Bot is not locked to any channel.")
            
            else:
                await ctx.send("❌ Invalid action! Use:\n• `!killclip channel` - Lock bot to this channel\n• `!killclip reset` - Remove channel lock\n• `!killclip` - Check current setting")
        
        @self.bot.command(name='help_clip')
        async def help_command(ctx):
            """Show help information for the clipping bot."""
            embed = discord.Embed(
                title="🎮 Gaming Clip Bot Help",
                description="Automatically detects kills in gaming videos and creates clips!",
                color=0x00ff00
            )
            embed.add_field(
                name="How to use:",
                value="• Upload a video file (mp4, avi, mov, mkv)\n• The bot will automatically detect kills\n• Use `!clip` command for manual processing",
                inline=False
            )
            embed.add_field(
                name="Supported games:",
                value="• Call of Duty (Black Ops 6, MW, Warzone)\n• Detects hitmarkers and kill indicators",
                inline=False
            )
            embed.add_field(
                name="Commands:",
                value="• `!clip` - Process attached video\n• `!purge [number]` - Delete messages (requires permission)\n• `!killclip channel` - Lock bot to current channel (admin only)\n• `!killclip reset` - Remove channel lock (admin only)\n• `!help_clip` - Show this help",
                inline=False
            )
            embed.add_field(
                name="Clip settings:",
                value="• 5 seconds before kill\n• 3 seconds after kill\n• Detects hitmarkers, points, and indicators",
                inline=False
            )
            await ctx.send(embed=embed)
    
    def is_video_file(self, filename):
        """Check if the file is a supported video format."""
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv', '.wmv']
        return any(filename.lower().endswith(ext) for ext in video_extensions)
    
    async def process_video_attachment(self, message, attachment):
        """Process a video attachment to detect kills and create clips."""
        try:
            # Send initial processing message
            processing_msg = await message.channel.send(
                f"🎬 Processing video: `{attachment.filename}`...\n"
                f"📁 File size: {attachment.size / (1024*1024):.1f} MB"
            )
            
            # Check file size (Discord has limits)
            if attachment.size > Config.MAX_FILE_SIZE:
                await processing_msg.edit(
                    content=f"❌ File too large! Maximum size is {Config.MAX_FILE_SIZE / (1024*1024):.0f} MB"
                )
                return
            
            # Download the video file
            temp_input_path = None
            try:
                temp_input_path = await self.download_video(attachment)
                
                # Update processing message
                await processing_msg.edit(
                    content=f"🎬 Processing video: `{attachment.filename}`...\n"
                    f"🔍 Analyzing frames for kill detection..."
                )
                
                # Process the video to detect kills and create clips
                clips = await self.video_processor.process_video(temp_input_path)
                
                if not clips:
                    await processing_msg.edit(
                        content=f"😕 No kills detected in `{attachment.filename}`\n"
                        f"Make sure the video contains Call of Duty gameplay with visible kill indicators!"
                    )
                    return
                
                # Update message with results
                await processing_msg.edit(
                    content=f"🎯 Found {len(clips)} kill(s) in `{attachment.filename}`!\n"
                    f"📤 Uploading clips..."
                )
                
                # Upload clips to Discord
                await self.upload_clips(message.channel, clips, attachment.filename)
                
                # Final success message
                await processing_msg.edit(
                    content=f"✅ Successfully processed `{attachment.filename}`!\n"
                    f"🎯 Created {len(clips)} clip(s)"
                )
                
            except Exception as e:
                logger.error(f"Error processing video: {e}")
                await processing_msg.edit(
                    content=f"❌ Error processing `{attachment.filename}`: {str(e)}"
                )
            
            finally:
                # Clean up temporary files
                if temp_input_path and os.path.exists(temp_input_path):
                    try:
                        os.remove(temp_input_path)
                    except Exception as e:
                        logger.warning(f"Failed to remove temp file: {e}")
        
        except Exception as e:
            logger.error(f"Unexpected error in process_video_attachment: {e}")
            await message.channel.send(f"❌ Unexpected error: {str(e)}")
    
    async def download_video(self, attachment):
        """Download video attachment to temporary file."""
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as temp_file:
            temp_path = temp_file.name
        
        async with aiohttp.ClientSession() as session:
            async with session.get(attachment.url) as response:
                if response.status == 200:
                    with open(temp_path, 'wb') as f:
                        async for chunk in response.content.iter_chunked(8192):
                            f.write(chunk)
                else:
                    raise Exception(f"Failed to download video: HTTP {response.status}")
        
        return temp_path
    
    async def upload_clips(self, channel, clips, original_filename):
        """Upload processed clips to Discord channel."""
        base_name = os.path.splitext(original_filename)[0]
        
        for i, clip_path in enumerate(clips, 1):
            try:
                if os.path.exists(clip_path):
                    file_size = os.path.getsize(clip_path)
                    
                    # Check if file size is within Discord limits (Discord's actual limit is ~100MB for most servers)
                    if file_size > Config.MAX_UPLOAD_SIZE:
                        await channel.send(f"⚠️ Clip {i} is too large to upload ({file_size / (1024*1024):.1f} MB). Discord limit is {Config.MAX_UPLOAD_SIZE / (1024*1024):.0f} MB.")
                        continue
                    
                    # Create Discord file object
                    clip_filename = f"{base_name}_kill_{i}.mp4"
                    with open(clip_path, 'rb') as f:
                        discord_file = discord.File(f, filename=clip_filename)
                        await channel.send(
                            f"🎯 Kill #{i} clip:",
                            file=discord_file
                        )
                
                # Clean up clip file
                try:
                    os.remove(clip_path)
                except Exception as e:
                    logger.warning(f"Failed to remove clip file: {e}")
                    
            except Exception as e:
                logger.error(f"Error uploading clip {i}: {e}")
                await channel.send(f"❌ Failed to upload clip {i}: {str(e)}")
    
    def run(self):
        """Start the Discord bot."""
        token = os.getenv('DISCORD_BOT_TOKEN')
        if not token:
            logger.error("DISCORD_BOT_TOKEN environment variable not set!")
            return
        
        try:
            self.bot.run(token)
        except Exception as e:
            logger.error(f"Failed to start bot: {e}")
