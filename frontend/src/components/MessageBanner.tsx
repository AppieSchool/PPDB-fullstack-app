import type {Message} from "../hooks/useMessage";
import "../styles/MessageBanner.css";

interface Props {
  message: Message | null;
  onClose: () => void;
}

/**
 * Props for the MessageBanner component.
 * 
 * @typedef {Object} MessageBannerProps
 * @property {Message | null} message - The message object containing text and type (success/error).
 * @property {() => void} onClose - Callback to close the banner.
 */

/**
 * A banner component for displaying feedback messages to the user.
 * 
 * @param {MessageBannerProps} props - The component props.
 * @returns {JSX.Element | null} The rendered MessageBanner component or null if no message.
 */
export default function MessageBanner({ message, onClose }: Props) {
  if (!message) return null;
  return (
    <div className={`message-banner ${message.type}`} onClick={onClose}>
      {message.text} <span className="message-close">×</span>
    </div>
  );
}